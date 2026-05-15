import sys
import io
from lexer.stream_reader import StreamReader
from lexer.lexer import Lexer
from parser.error_handler import ErrorHandler
from parser.parser import Parser
from parser.tree_printer import TreePrinterVisitor

def main():
    code = """
    enum LogLevel {
        INFO,           # domyślnie 0
        CRITICAL        # domyślnie 1
    }

    log_event(string msg, LogLevel level = LogLevel.INFO) {
        if (level == LogLevel.CRITICAL) {
            print("[CRITICAL] ", msg);
        } else {
            print("[INFO] ", msg);
        }
    }

    check_depth(int current) int {
        if (current <= 0) { return 0; }
        return 1 + check_depth(current - 1);
    }

    cleanup_logs(string path) bool {
        try {
            logs = Fileset(path, 0);
            
            trash = logs.filter_files().where(ext == ".log" and size < 1024);
            deleted_count = trash.count;
            
            trash.each($.delete());
            
            log_event("Oczyszczono " + deleted_count as string + " logów.", LogLevel.INFO);
            return true;

        } catch (err == IOError) {
            log_event("Błąd dysku: " + err.msg, LogLevel.CRITICAL);
            return false;
        } catch (err == PermissionError) {
            log_event("Brak uprawnień: " + err.msg, LogLevel.CRITICAL);
            return false;
        } catch (err) {
            log_event("Inny błąd [" + err.code as string + "]: " + err.msg, LogLevel.CRITICAL);
            return false;
        }
    }
    """

    try:
        # with open("file.loon", "r") as stream:
       with io.StringIO(code) as stream:
            reader = StreamReader(stream)
            lexer = Lexer(reader)
            error_handler = ErrorHandler()
            parser = Parser(lexer, error_handler)
            
            program = parser.parse_program()
            
            if error_handler.has_errors():
                print("--- Syntax errors found ---")
                error_handler.print_errors()
            else:
                print("--- Objects Tree ---\n")
                printer = TreePrinterVisitor()
                program.accept(printer)
                
    except Exception as e:
        print("Compilation aborted:")
        if 'error_handler' in locals():
            error_handler.print_errors()
        print(str(e))

if __name__ == "__main__":
    main()