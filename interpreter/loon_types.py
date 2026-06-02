import shutil
import warnings
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Union, List
from config import InterpreterConfig
import send2trash

_POSIX_BLOCK_SIZE = 512


class LoonObject:
    _PROPERTIES: frozenset = frozenset()
    _METHODS: frozenset = frozenset()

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
        self.path_obj = Path(path_str).resolve()
        self.path = str(self.path_obj)

    def exists(self) -> bool:
        return self.path_obj.exists()

    @abstractmethod
    def create(self) -> None: ...

    @abstractmethod
    def rename(self, new_name: str) -> 'LoonFSObject': ...

    @abstractmethod
    def copy_to(self, destination_path: str) -> 'LoonFSObject': ...

    @abstractmethod
    def move_to(self, destination_path: str) -> 'LoonFSObject': ...

    @abstractmethod
    def delete(self, permanent: bool = False) -> 'LoonFSObject': ...


class LoonFile(LoonFSObject):
    _PROPERTIES = LoonFSObject._PROPERTIES | frozenset({'fullname', 'name', 'ext', 'size', 'allocated_size'})

    def __init__(self, path_str: str):
        super().__init__(path_str)
        self.fullname = self.path_obj.name
        self.name = self.path_obj.stem if self.path_obj.stem else self.path_obj.name
        self.ext = self.path_obj.suffix
        self.size, self.allocated_size = self._read_sizes(self.path_obj)

    def rename(self, new_name: str) -> 'LoonFile':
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
            raise OSError(f"Cannot rename. File already exists: '{new_path}'.")
        self.path_obj.rename(new_path)
        return LoonFile(str(new_path))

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

    def copy_to(self, destination_path: str) -> 'LoonFile':
        if not self.path_obj.exists():
            raise OSError(f"Cannot copy. Source does not exist: '{self.path}'.")
        dest_dir = Path(destination_path)
        dest_path = dest_dir / self.path_obj.name
        if dest_path.exists():
            raise OSError(f"Cannot copy. File already exists: '{dest_path}'.")
        dest_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(str(self.path_obj), str(dest_path))
        return LoonFile(str(dest_path))

    def move_to(self, destination_path: str) -> 'LoonFile':
        if not self.path_obj.exists():
            raise OSError(f"Cannot move. Source does not exist: '{self.path}'.")
        dest_dir = Path(destination_path)
        dest_path = dest_dir / self.path_obj.name
        if dest_path.exists():
            raise OSError(f"Cannot move. File already exists: '{dest_path}'.")
        dest_dir.mkdir(parents=True, exist_ok=True)
        shutil.move(str(self.path_obj), str(dest_path))
        return LoonFile(str(dest_path))

    def delete(self, permanent: bool = False) -> 'LoonFile':
        if not self.path_obj.exists():
            raise OSError(f"Cannot delete. Path does not exist: '{self.path}'.")
        if permanent:
            self.path_obj.unlink()
        else:
            send2trash.send2trash(str(self.path_obj))
        return LoonFile(self.path)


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

    def copy_to(self, destination_path: str) -> 'LoonDirectory':
        if not self.path_obj.exists():
            raise OSError(f"Cannot copy. Source does not exist: '{self.path}'.")
        dest_dir = Path(destination_path)
        dest_path = dest_dir / self.path_obj.name
        if dest_path.exists():
            raise OSError(f"Cannot copy. Directory already exists: '{dest_path}'.")
        dest_dir.mkdir(parents=True, exist_ok=True)
        shutil.copytree(str(self.path_obj), str(dest_path))
        return LoonDirectory(str(dest_path))

    def move_to(self, destination_path: str) -> 'LoonDirectory':
        if not self.path_obj.exists():
            raise OSError(f"Cannot move. Source does not exist: '{self.path}'.")
        dest_dir = Path(destination_path)
        dest_path = dest_dir / self.path_obj.name
        if dest_path.exists():
            raise OSError(f"Cannot move. Directory already exists: '{dest_path}'.")
        dest_dir.mkdir(parents=True, exist_ok=True)
        shutil.move(str(self.path_obj), str(dest_path))
        return LoonDirectory(str(dest_path))

    def rename(self, new_name: str) -> 'LoonDirectory':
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
            raise OSError(f"Cannot rename. Directory already exists: '{new_path}'.")
        self.path_obj.rename(new_path)
        return LoonDirectory(str(new_path))

    def delete(self, permanent: bool = False) -> 'LoonDirectory':
        if not self.path_obj.exists():
            raise OSError(f"Cannot delete. Path does not exist: '{self.path}'.")
        if permanent:
            shutil.rmtree(str(self.path_obj))
        else:
            send2trash.send2trash(str(self.path_obj))
        return LoonDirectory(self.path)

# TODO: refactor

class LoonFileset(LoonObject):
    _PROPERTIES = frozenset({'count', 'size', 'allocated_size'})
    _METHODS = frozenset({'filter_dirs', 'filter_files', 'first', 'last', 'take_first', 'take_last', 'where', 'order_ascending', 'order_descending', 'each', 'copy_to', 'move_to', 'delete'})

    def __init__(self, path: str = None, max_depth: int = 0):
        self._elements: dict[str, Union[LoonFile, LoonDirectory]] = {}
        self._sorted_elements_cache: List[Union[LoonFile, LoonDirectory]] = None
        self._explicit_order: List[Union[LoonFile, LoonDirectory]] = None
        if path is not None:
            if max_depth < -1:
                raise ValueError(f"max_depth cannot be less than -1 (got {max_depth}).")
            target = Path(path).resolve()
            if target.is_dir():
                self._scan(target, 0, max_depth)

    def _add_element(self, element: Union[LoonFile, LoonDirectory]) -> None:
        self._elements[element.path] = element
        self._sorted_elements_cache = None

    def _set_explicit_order(self, ordered: List[Union[LoonFile, LoonDirectory]]) -> None:
        self._explicit_order = list(ordered)

    def _get_elements_sorted(self) -> List[Union[LoonFile, LoonDirectory]]:
        if self._explicit_order is not None:
            return self._explicit_order
        if self._sorted_elements_cache is None:
            self._sorted_elements_cache = [self._elements[k] for k in sorted(self._elements.keys())]
        return self._sorted_elements_cache

    @property
    def count(self) -> int:
        return len(self._elements)

    @property
    def size(self) -> int:
        return sum(item.size for item in self._elements.values() if isinstance(item, LoonFile))

    @property
    def allocated_size(self) -> int:
        return sum(item.allocated_size for item in self._elements.values() if isinstance(item, LoonFile))

    def filter_dirs(self) -> 'LoonFileset':
        result = LoonFileset()
        ordered = []
        for elem in self._get_elements_sorted():
            if isinstance(elem, LoonDirectory):
                result._add_element(elem)
                ordered.append(elem)
        if self._explicit_order is not None:
            result._set_explicit_order(ordered)
        return result

    def filter_files(self) -> 'LoonFileset':
        result = LoonFileset()
        ordered = []
        for elem in self._get_elements_sorted():
            if isinstance(elem, LoonFile):
                result._add_element(elem)
                ordered.append(elem)
        if self._explicit_order is not None:
            result._set_explicit_order(ordered)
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
        result._set_explicit_order(sliced)
        return result

    def take_last(self, count: int) -> 'LoonFileset':
        if count < 0:
            raise ValueError(f"'take_last' count must be non-negative, got {count}.")
        elems = self._get_elements_sorted()
        sliced = elems[-count:] if count > 0 else []
        result = LoonFileset()
        for elem in sliced:
            result._add_element(elem)
        result._set_explicit_order(sliced)
        return result

    def where(self, predicate) -> 'LoonFileset':
        result = LoonFileset()
        ordered = []
        for element in self._get_elements_sorted():
            if predicate(element):
                result._add_element(element)
                ordered.append(element)
        if self._explicit_order is not None:
            result._set_explicit_order(ordered)
        return result

    def order_ascending(self, key_func) -> 'LoonFileset':
        return self._order_by(key_func, reverse=False)

    def order_descending(self, key_func) -> 'LoonFileset':
        return self._order_by(key_func, reverse=True)

    def _order_by(self, key_func, reverse: bool) -> 'LoonFileset':
        keyed = [(key_func(elem), elem) for elem in self._get_elements_sorted()]
        keyed.sort(key=lambda x: x[0], reverse=reverse)
        result = LoonFileset()
        ordered = []
        for _, elem in keyed:
            result._add_element(elem)
            ordered.append(elem)
        result._set_explicit_order(ordered)
        return result

    def each(self, action) -> None:
        for element in self._get_elements_sorted():
            action(element)

    def copy_to(self, destination_path: str) -> None:
        dest = Path(destination_path)
        if dest.exists() and not dest.is_dir():
            raise OSError(f"Destination '{destination_path}' exists and is not a directory.")
        for elem in self._get_elements_sorted():
            elem.copy_to(destination_path)

    def move_to(self, destination_path: str) -> None:
        dest = Path(destination_path)
        if dest.exists() and not dest.is_dir():
            raise OSError(f"Destination '{destination_path}' exists and is not a directory.")
        for elem in list(self._get_elements_sorted()):
            elem.move_to(destination_path)

    def delete(self, permanent: bool = False) -> None:
        for elem in list(self._get_elements_sorted()):
            elem.delete(permanent)

    def __sub__(self, other: Union['LoonFileset', 'LoonFSObject']) -> 'LoonFileset':
        if isinstance(other, LoonFileset):
            to_remove = set(other._elements) & set(self._elements)
            if not to_remove:
                return self
            result = LoonFileset()
            for elem in self._get_elements_sorted():
                if elem.path not in to_remove:
                    result._add_element(elem)
            return result
        if isinstance(other, LoonFSObject):
            if other.path not in self._elements:
                return self
            result = LoonFileset()
            for elem in self._get_elements_sorted():
                if elem.path != other.path:
                    result._add_element(elem)
            return result
        return NotImplemented

    def __add__(self, other: Union['LoonFileset', 'LoonFSObject']) -> 'LoonFileset':
        if isinstance(other, LoonFileset):
            left_keys, right_keys = set(self._elements), set(other._elements)
            if right_keys <= left_keys:
                return self
            if left_keys <= right_keys:
                return other
            result = LoonFileset()
            for elem in (*self._get_elements_sorted(), *other._get_elements_sorted()):
                result._add_element(elem)
            return result
        if isinstance(other, LoonFSObject):
            if other.path in self._elements:
                return self
            result = LoonFileset()
            for elem in self._get_elements_sorted():
                result._add_element(elem)
            result._add_element(other)
            return result
        return NotImplemented

    def _scan(self, current_dir: Path, current_depth: int, max_depth: int) -> None:
        if max_depth != -1 and current_depth > max_depth:
            return
        if current_depth > InterpreterConfig.max_scan_depth:
            raise RecursionError(
                f"Maximum directory scanning depth ({InterpreterConfig.max_scan_depth}) exceeded."
            )
        for item in current_dir.iterdir():
            if item.is_file():
                self._add_element(LoonFile(str(item)))
            elif item.is_dir():
                self._add_element(LoonDirectory(str(item)))
                self._scan(item, current_depth + 1, max_depth)

    def __iter__(self):
        return iter(self._get_elements_sorted())

    def __eq__(self, other) -> bool:
        if not isinstance(other, LoonFileset):
            return False
        return set(self._elements.keys()) == set(other._elements.keys())

    def __repr__(self):
        if self.count == 0:
            return "<Fileset [empty]>"
        sorted_elems = self._get_elements_sorted()
        preview = ", ".join(f'"{e.path}"' for e in sorted_elems[:3])
        if self.count > 3:
            preview += ", ..."
        return f"<Fileset [{self.count} elements]: {preview}>"
