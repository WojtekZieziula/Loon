import os
import shutil
import warnings
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Union
import send2trash

_POSIX_BLOCK_SIZE = 512
_FILESET_REPR_PREVIEW_COUNT = 3

_SUBTRACT_MAP = {
        'LoonFileset':   lambda other: set(other._elements),
        'LoonFile':      lambda other: {other.path},
        'LoonDirectory': lambda other: {other.path},
    }

_ADD_MAP = {
    'LoonFileset':   lambda other: (set(other._elements), other._get_elements_sorted()),
    'LoonFile':      lambda other: ({other.path}, [other]),
    'LoonDirectory': lambda other: ({other.path}, [other]),
}

class LoonObject:
    _PROPERTIES: frozenset = frozenset()
    _METHODS: frozenset = frozenset()
    _DOLLAR_METHODS: frozenset = frozenset()
    _ORDER_METHODS: frozenset = frozenset()

    def is_valid_property(self, name: str) -> bool:
        return name in type(self)._PROPERTIES

    def get_property(self, name: str) -> Any:
        return getattr(self, name)

    def is_valid_method(self, name: str) -> bool:
        return name in type(self)._METHODS

class LoonEnum(LoonObject):
    def __init__(self, type_name: str):
        self.type_name = type_name
        self.items: dict[str, 'LoonEnumItem'] = {}

    def add_item(self, item_name: str, value: int) -> None:
        self.items[item_name] = LoonEnumItem(self, item_name, value)

    def is_valid_property(self, name: str) -> bool:
        return name in self.items

    def get_property(self, name: str) -> Any:
        return self.items[name]


class LoonEnumItem(LoonObject):
    def __init__(self, enum: LoonEnum, item_name: str, value: int):
        self.enum = enum
        self.item_name = item_name
        self.value = value

    @property
    def type_name(self) -> str:
        return self.enum.type_name

    def __repr__(self):
        return self.item_name

    def __eq__(self, other):
        if not isinstance(other, LoonEnumItem):
            return NotImplemented
        return self.type_name == other.type_name and self.value == other.value


class LoonError(LoonObject, Exception):
    _PROPERTIES = frozenset({'code', 'msg', 'source'})

    def __init__(self, code: LoonEnumItem, msg: str, source: str):
        self.code = code
        self.msg = msg
        self.source = source

    def __repr__(self):
        return f"<Error [{self.code.item_name}]: {self.msg}>"

    __str__ = __repr__


class LoonFSObject(LoonObject, ABC):
    _PROPERTIES = frozenset({'path'})
    _METHODS = frozenset({'exists', 'create', 'copy_to', 'move_to', 'rename', 'delete'})

    def __init__(self, path_str: str):
        raw = Path(path_str)
        if raw.is_symlink():
            self.path_obj = Path(os.path.abspath(path_str))
        else:
            self.path_obj = raw.resolve()
        self.path = str(self.path_obj)

    def exists(self) -> bool:
        return self.path_obj.exists()

    def rename(self, new_name: str) -> 'LoonFSObject':
        if not new_name:
            raise ValueError("New name must not be empty.")
        if new_name in ('.', '..'):
            raise ValueError(f"New name must not be '.' or '..'.")
        if '/' in new_name or '\\' in new_name:
            raise ValueError(f"New name must not contain path separators: '{new_name}'.")
        if not self.path_obj.exists():
            raise OSError(f"Cannot rename. Source does not exist: '{self.path}'.")
        new_path = self.path_obj.parent / new_name
        if new_path.exists():
            raise OSError(f"Cannot rename. {type(self).__name__[4:]} already exists: '{new_path}'.")
        self.path_obj.rename(new_path)
        return type(self)(str(new_path))

    def copy_to(self, destination_path: str) -> 'LoonFSObject':
        if not self.path_obj.exists():
            raise OSError(f"Cannot copy. Source does not exist: '{self.path}'.")
        dest_dir = Path(destination_path)
        dest_path = dest_dir / self.path_obj.name
        if dest_path.exists():
            raise OSError(f"Cannot copy. {type(self).__name__[4:]} already exists: '{dest_path}'.")
        dest_dir.mkdir(parents=True, exist_ok=True)
        self._do_copy(str(self.path_obj), str(dest_path))
        return type(self)(str(dest_path))

    def move_to(self, destination_path: str) -> 'LoonFSObject':
        if not self.path_obj.exists():
            raise OSError(f"Cannot move. Source does not exist: '{self.path}'.")
        dest_dir = Path(destination_path)
        dest_path = dest_dir / self.path_obj.name
        if dest_path.exists():
            raise OSError(f"Cannot move. {type(self).__name__[4:]} already exists: '{dest_path}'.")
        dest_dir.mkdir(parents=True, exist_ok=True)
        shutil.move(str(self.path_obj), str(dest_path))
        return type(self)(str(dest_path))

    def delete(self, permanent: bool = False) -> 'LoonFSObject':
        if not self.path_obj.exists():
            raise OSError(f"Cannot delete. Path does not exist: '{self.path}'.")
        if permanent:
            self._do_delete_permanent()
        else:
            send2trash.send2trash(str(self.path_obj))
        return type(self)(self.path)

    @abstractmethod
    def create(self) -> None: ...

    @abstractmethod
    def _do_copy(self, src: str, dest: str) -> None: ...

    @abstractmethod
    def _do_delete_permanent(self) -> None: ...


class LoonFile(LoonFSObject):
    _PROPERTIES = LoonFSObject._PROPERTIES | frozenset({'fullname', 'name', 'ext', 'size', 'allocated_size'})

    def __init__(self, path_str: str):
        super().__init__(path_str)
        self.fullname = self.path_obj.name
        self.name = self.path_obj.stem if self.path_obj.stem else self.path_obj.name
        self.ext = self.path_obj.suffix
        self.size, self.allocated_size = self._read_sizes(self.path_obj)

    def __eq__(self, other):
        if not isinstance(other, LoonFile):
            return NotImplemented
        return self.path == other.path

    def __repr__(self):
        return f"<File: {self.path}>"

    @staticmethod
    def _read_sizes(path_obj: Path) -> tuple:
        if not path_obj.is_file():
            return 0, 0
        stat = path_obj.stat()
        if hasattr(stat, 'st_blocks'):
            allocated = stat.st_blocks * _POSIX_BLOCK_SIZE
        else:
            warnings.warn(
                f"'st_blocks' is not available on this platform; 'allocated_size' will be 0 for '{path_obj}'.",
                RuntimeWarning,
                stacklevel=2,
            )
            allocated = 0
        return stat.st_size, allocated

    def create(self) -> None:
        if self.path_obj.exists():
            raise OSError(f"Cannot create file. Path already exists: '{self.path}'.")
        self.path_obj.parent.mkdir(parents=True, exist_ok=True)
        self.path_obj.touch()

    def _do_copy(self, src: str, dest: str) -> None:
        shutil.copy2(src, dest, follow_symlinks=False)

    def _do_delete_permanent(self) -> None:
        self.path_obj.unlink()


class LoonDirectory(LoonFSObject):
    _PROPERTIES = LoonFSObject._PROPERTIES | frozenset({'name'})
    _METHODS = LoonFSObject._METHODS | frozenset({'up', 'down'})

    def __init__(self, path_str: str):
        super().__init__(path_str)
        self.name = self.path_obj.name

    def __eq__(self, other):
        if not isinstance(other, LoonDirectory):
            return NotImplemented
        return self.path == other.path

    def __repr__(self):
        return f"<Directory: {self.path}>"

    def up(self) -> 'LoonDirectory':
        parent = self.path_obj.parent
        if parent == self.path_obj:
            raise ValueError("Cannot navigate up from the filesystem root.")
        return LoonDirectory(str(parent))

    def down(self, child_name: str) -> 'LoonDirectory':
        if not child_name:
            raise ValueError("Child name must not be empty.")
        if child_name in ('.', '..'):
            raise ValueError(f"Child name must not be '.' or '..'.")
        if '/' in child_name or '\\' in child_name:
            raise ValueError(f"Child name must not contain path separators: '{child_name}'.")
        return LoonDirectory(str(self.path_obj / child_name))

    def create(self) -> None:
        if self.path_obj.exists():
            raise OSError(f"Cannot create directory. Path already exists: '{self.path}'.")
        self.path_obj.mkdir(parents=True)

    def _do_copy(self, src: str, dest: str) -> None:
        if self.path_obj.is_symlink():
            os.symlink(os.readlink(src), dest)
        else:
            shutil.copytree(src, dest, symlinks=True)

    def _do_delete_permanent(self) -> None:
        if self.path_obj.is_symlink():
            self.path_obj.unlink()
        else:
            shutil.rmtree(str(self.path_obj))


class LoonFileset(LoonObject):
    _PROPERTIES = frozenset({'count', 'size', 'allocated_size'})
    _METHODS = frozenset({'filter_dirs', 'filter_files', 'first', 'last', 'take_first', 'take_last', 'where', 'order_ascending', 'order_descending', 'each', 'copy_to', 'move_to', 'delete'})
    _DOLLAR_METHODS       = frozenset({'where', 'each', 'order_ascending', 'order_descending'})
    _BOOL_DOLLAR_METHODS  = frozenset({'where'})
    _ORDER_DOLLAR_METHODS = frozenset({'order_ascending', 'order_descending'})

    def __init__(self, path: str = None, max_depth: int = 0):
        self._elements: dict[str, Union[LoonFile, LoonDirectory]] = {}
        self._default_order_cache: list[Union[LoonFile, LoonDirectory]] | None = None
        self._custom_order: list[Union[LoonFile, LoonDirectory]] | None = None
        if path is not None:
            if max_depth < -1:
                raise ValueError(f"max_depth cannot be less than -1 (got {max_depth}).")
            target = Path(path).resolve()
            if target.is_dir():
                self._scan(target, 0, max_depth)

    def _scan(self, current_dir: Path, current_depth: int, max_depth: int) -> None:
        if max_depth != -1 and current_depth > max_depth:
            return
        for child_path in current_dir.iterdir():
            is_link = child_path.is_symlink()
            if child_path.is_file():
                self._add_element(LoonFile(str(child_path)))
            elif child_path.is_dir():
                self._add_element(LoonDirectory(str(child_path)))
                if not is_link:
                    self._scan(child_path, current_depth + 1, max_depth)

    def _add_element(self, element: Union[LoonFile, LoonDirectory]) -> None:
        self._elements[element.path] = element
        self._default_order_cache = None

    @property
    def count(self) -> int:
        return len(self._elements)

    @property
    def size(self) -> int:
        return sum(item.size for item in self._elements.values() if isinstance(item, LoonFile))

    @property
    def allocated_size(self) -> int:
        return sum(item.allocated_size for item in self._elements.values() if isinstance(item, LoonFile))

    def _set_custom_order(self, ordered: list[Union[LoonFile, LoonDirectory]]) -> None:
        self._custom_order = list(ordered)

    def _get_elements_sorted(self) -> list[Union[LoonFile, LoonDirectory]]:
        if self._custom_order is not None:
            return self._custom_order
        if self._default_order_cache is None:
            self._default_order_cache = [self._elements[k] for k in sorted(self._elements.keys())]
        return self._default_order_cache

    def where(self, predicate) -> 'LoonFileset':
        result = LoonFileset()
        filtered = [elem for elem in self._get_elements_sorted() if predicate(elem)]
        for elem in filtered:
            result._add_element(elem)
        if self._custom_order is not None:
            result._set_custom_order(filtered)
        return result

    def filter_dirs(self) -> 'LoonFileset':
        result = LoonFileset()
        dirs = [elem for elem in self._get_elements_sorted() if isinstance(elem, LoonDirectory)]
        for elem in dirs:
            result._add_element(elem)
        if self._custom_order is not None:
            result._set_custom_order(dirs)
        return result

    def filter_files(self) -> 'LoonFileset':
        result = LoonFileset()
        files = [elem for elem in self._get_elements_sorted() if isinstance(elem, LoonFile)]
        for elem in files:
            result._add_element(elem)
        if self._custom_order is not None:
            result._set_custom_order(files)
        return result

    def order_ascending(self, key_func) -> 'LoonFileset':
        return self._order_by(key_func, reverse=False)

    def order_descending(self, key_func) -> 'LoonFileset':
        return self._order_by(key_func, reverse=True)

    def _order_by(self, key_func, reverse: bool) -> 'LoonFileset':
        ordered = sorted(self._get_elements_sorted(), key=key_func, reverse=reverse)
        result = LoonFileset()
        for elem in ordered:
            result._add_element(elem)
        result._set_custom_order(ordered)
        return result

    def first(self) -> Union[LoonFile, LoonDirectory]:
        elems = self._get_elements_sorted()
        if not elems:
            raise ValueError("Cannot call 'first()' on an empty Fileset.")
        return elems[0]

    def last(self) -> Union[LoonFile, LoonDirectory]:
        elems = self._get_elements_sorted()
        if not elems:
            raise ValueError("Cannot call 'last()' on an empty Fileset.")
        return elems[-1]

    def take_first(self, count: int) -> 'LoonFileset':
        if count < 0:
            raise ValueError(f"'take_first' count must be non-negative, got {count}.")
        sliced = self._get_elements_sorted()[:count]
        result = LoonFileset()
        for elem in sliced:
            result._add_element(elem)
        result._set_custom_order(sliced)
        return result

    def take_last(self, count: int) -> 'LoonFileset':
        if count < 0:
            raise ValueError(f"'take_last' count must be non-negative, got {count}.")
        elems = self._get_elements_sorted()
        sliced = elems[-count:] if count > 0 else []
        result = LoonFileset()
        for elem in sliced:
            result._add_element(elem)
        result._set_custom_order(sliced)
        return result

    def each(self, action) -> None:
        for element in self._get_elements_sorted():
            action(element)

    def _top_level_elements(self) -> list[Union[LoonFile, LoonDirectory]]:
        elements = self._get_elements_sorted()
        dir_paths = [Path(elem.path) for elem in elements if isinstance(elem, LoonDirectory)]
        return [
            elem for elem in elements
            if not any(directory in Path(elem.path).parents for directory in dir_paths)
        ]

    def _check_dest_conflicts(self, destination_path: str) -> None:
        dest = Path(destination_path)
        if dest.exists() and not dest.is_dir():
            raise OSError(f"Destination '{destination_path}' exists and is not a directory.")
        for elem in self._top_level_elements():
            dest_path = dest / Path(elem.path).name
            if dest_path.exists():
                raise OSError(
                    f"Cannot copy. {type(elem).__name__[4:]} already exists: '{dest_path}'."
                )

    def copy_to(self, destination_path: str) -> 'LoonFileset':
        self._check_dest_conflicts(destination_path)
        result = LoonFileset()
        for elem in self._top_level_elements():
            result._add_element(elem.copy_to(destination_path))
        return result

    def move_to(self, destination_path: str) -> 'LoonFileset':
        self._check_dest_conflicts(destination_path)
        result = LoonFileset()
        for elem in self._top_level_elements():
            result._add_element(elem.move_to(destination_path))
        return result

    def delete(self, permanent: bool = False) -> 'LoonFileset':
        top_level = self._top_level_elements()
        for elem in top_level:
            if not Path(elem.path).exists():
                raise OSError(f"Cannot delete. Path does not exist: '{elem.path}'.")
        result = LoonFileset()
        for elem in top_level:
            result._add_element(elem.delete(permanent))
        return result

    def __sub__(self, other: Union['LoonFileset', 'LoonFSObject']) -> 'LoonFileset':
        get_paths = _SUBTRACT_MAP.get(type(other).__name__)
        if get_paths is None:
            return NotImplemented
        paths_to_remove = get_paths(other)
        paths_to_remove &= set(self._elements)
        if not paths_to_remove:
            return self
        remaining = [elem for elem in self._get_elements_sorted() if elem.path not in paths_to_remove]
        result = LoonFileset()
        for elem in remaining:
            result._add_element(elem)
        if self._custom_order is not None:
            result._set_custom_order(remaining)
        return result

    def __add__(self, other: Union['LoonFileset', 'LoonFSObject']) -> 'LoonFileset':
        entry = _ADD_MAP.get(type(other).__name__)
        if entry is None:
            return NotImplemented
        right_keys, right_elems = entry(other)
        if right_keys <= set(self._elements):
            return self
        result = LoonFileset()
        for elem in (*self._get_elements_sorted(), *right_elems):
            result._add_element(elem)
        return result

    def __iter__(self):
        return iter(self._get_elements_sorted())

    def __eq__(self, other):
        if not isinstance(other, LoonFileset):
            return NotImplemented
        return set(self._elements.keys()) == set(other._elements.keys())

    def __repr__(self):
        if self.count == 0:
            return "<Fileset [empty]>"
        sorted_elems = self._get_elements_sorted()
        preview = ", ".join(f'"{e.path}"' for e in sorted_elems[:_FILESET_REPR_PREVIEW_COUNT])
        if self.count > _FILESET_REPR_PREVIEW_COUNT:
            preview += ", ..."
        return f"<Fileset [{self.count} elements]: {preview}>"
