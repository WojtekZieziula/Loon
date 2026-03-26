### Wstęp

**Loon** jest skryptowym językiem programowania zaprojektowanym w celu ułatwienia i automatyzacji zadań związanych z zarządzaniem fizycznym systemem plików i katalogów. Łączy on uniwersalność klasycznych konstrukcji programistycznych z niestandardowymi typami danych, dedykowanymi stricte do operacji dyskowych. Dzięki rygorystycznemu systemowi typów oraz traktowaniu danych jako niemutowalnych zbiorów, język ten uodparnia skrypty na typowe błędy spotykane w klasycznych językach powłoki, takie jak użycie niezainicjowanych zmiennych czy kontynuowanie pracy programu pomimo awarii kluczowych operacji. W rezultacie programista otrzymuje narzędzie, które pozwala zarządzać strukturą plików w sposób zwięzły, czytelny i w pełni kontrolowany.

### 1. Wymagania

#### 1.1. Wymagania funkcjonalne

* Silne i statyczne typowanie z obsługą typów prymitywnych (`int`, `float`, `bool`, `string`) oraz złożonych (`File`, `Fileset`).
* Interakcja z użytkownikiem poprzez konsolę (`print`, `input`) oraz obsługa standardowych strumieni `stdin`, `stdout` i `stderr`.
* Bezpośrednie skanowanie katalogów (`scan_dir`), kopiowanie, przenoszenie, usuwanie oraz zmiana nazw plików i folderów z poziomu skryptu.
* Dedykowane, bezpieczne operatory (np. złączenia i różnice zbiorów) oraz funkcje wbudowane pozwalające na filtrowanie wyników wyszukiwania (po nazwie, rozszerzeniu, rozmiarze lub typie).
* Obsługa instrukcji warunkowych (`if/else if/else`), pętli warunkowych (`while`), bezpiecznych pętli iteracyjnych (`foreach`) oraz instrukcji skoku (`break`, `continue`).
* Możliwość deklarowania własnych funkcji (w tym obsługujących rekurencję) z parametrami opcjonalnymi i domyślnymi wartościami.

#### 1.2. Wymagania niefunkcjonalne

* Interpreter oraz wbudowane mechanizmy języka (np. obsługa ścieżek bezwzględnych) są projektowane natywnie dla systemów z rodziny Linux/POSIX.
* Interpreter zrealizowany w języku Python, oparty na klasycznym potoku przetwarzania (Lexer -> Parser -> AST -> Visitor).
* Całkowita niemutowalność reprezentacji danych w pamięci (zmiennych i obiektów) w celu zapobiegania ukrytym efektom ubocznym wewnątrz logiki skryptu (np. niejawnej modyfikacji oryginalnego zbioru plików wewnątrz funkcji).
* Bezwzględne przerywanie skryptu w przypadku nieobsłużonych błędów (np. brak uprawnień do pliku).
* Optymalizacja zużycia pamięci poprzez przekazywanie typów złożonych przez referencję oraz realizację kolekcji w oparciu o tablice mieszające (Hash Sets).
* Standaryzacja komunikatów o błędach za pomocą numerycznych kodów błędu czasu wykonania. Każdy błąd musi informować użytkownika o dokładnej lokalizacji problemu (numer linii i kolumny) oraz jasno precyzować naturę usterki.
* Mechanizm akumulacji błędów na etapie parsowania, pozwalający na znalezienie i wypisanie wielu usterek składniowych podczas pojedynczego uruchomienia interpretera, zamiast przerywania pracy po pierwszym błędzie.

---

### 2. Typy danych i zmienne

Język charakteryzuje się statycznym i silnym typowaniem - każda zmienna w momencie deklaracji musi mieć jawnie określony typ, a interpreter rygorystycznie pilnuje zgodności typów podczas przypisywania i wykonywania operacji (jednak w celu zapewnienia większej elastyczności i zwiększenia wygody użytkownika zdefiniowana została zamknięta lista dozwolonych, niejawnych konwersji).

#### 2.1. Wbudowane typy danych

Język operuje na 6 podstawowych typach danych:

1. **`int`** 
   * Reprezentuje 64-bitową liczbę całkowitą ze znakiem (zakres od `-9 223 372 036 854 775 808` do `9 223 372 036 854 775 807`). 
   * Próba przypisania wartości przekraczającej ten zakres lub wynik operacji arytmetycznej przekraczający ten zakres skutkuje zgłoszeniem błędu czasu wykonania (`ArithmeticError`) i przerwaniem wykonywania programu.

2. **`float`** 
   * Reprezentuje 64-bitową liczbę zmiennoprzecinkową podwójnej precyzji (zgodnie ze standardem IEEE 754, zakres od ok. `±2.23e-308` do `±1.80e+308`). 
   * Próba przypisania wartości przekraczającej ten zakres lub wynik operacji arytmetycznej przekraczający dopuszczalny zakres skutkuje zgłoszeniem błędu czasu wykonania (`ArithmeticError`) i przerwaniem wykonywania programu. 
   * **Rzutowanie niejawne:** Język dopuszcza bezpieczną promocję typu `int` na `float` w wyrażeniach arytmetycznych (np. dodanie `int + float` zwróci `float`).

3. **`bool`** 
   * Przyjmuje wyłącznie wartości `true` lub `false`.
   * **Rzutowanie niejawne:** Dla wygody programisty język dopuszcza niejawne rzutowanie wewnątrz warunków instrukcji `if` oraz `while`, a także dla wszystkich operandów operatorów logicznych (`&&`, `||`, `!`):
      * Typy liczbowe (`int`, `float`) - wartość `0` (lub `0.0`) ewaluuje do `false`, każda inna do `true`.
      * Typ `string` - pusty ciąg znaków `""` ewaluuje do `false`, każdy inny do `true`.
      * Typ `Fileset` - pusty zbiór (`.count == 0`) ewaluuje do `false`, zbiór posiadający elementy do `true`.
      * Typ `File` - zawsze ewaluuje do `true` (istnienie obiektu jest równoznaczne z prawdą)

4. **`string`**
   * Ograniczony obustronnie cudzysłowem, np. `"text"`.
   * Może zawierać dowolne znaki. Wspiera znaki ucieczki: `\n`, `\t`, `\"` oraz `\\`. Wystąpienie niezamkniętego cudzysłowu do końca linii kodu generuje błąd leksykalny.

5. **`File`**
   * Reprezentuje pojedynczy plik lub katalog w systemie.   
   * **Wszystkie atrybuty obiektu `File` są właściwościami tylko do odczytu** Próba ręcznego przypisania im nowej wartości (np. `plik.name = "new_name"`) skutkuje błędem semantycznym. Fizyczna modyfikacja plików odbywa się wyłącznie poprzez funkcje wbudowane.
   * Obiekt `File` jest snapshotem metadanych pliku, pobranym dokładnie w momencie wykonania funkcji skanującej (np. `scan_dir`). Jeśli plik zostanie zmodyfikowany przez zewnętrzny proces już po jego zeskanowaniu, stan obiektu `File` wewnątrz skryptu pozostanie niezmieniony zachowując gwarancję niemutowalności w czasie działania programu.

   * **Obiekt jest plikiem**
      * `.name` -> zwraca typ `string` (nazwa bazowa pliku, bez końcowego rozszerzenia). W przypadku plików ukrytych typu POSIX (zaczynających się od kropki, np. `".bashrc"`), cała nazwa traktowana jest jako nazwa bazowa.
      * `.ext` -> zwraca typ `string` (rozszerzenie pliku wyodrębnione od ostatniej kropki w nazwie, wraz z tą kropką).
        * *Przykłady:*
          * Plik `document.pdf`: `.name == "document"`, `.ext == ".pdf"`
          * Plik `Makefile`: `.name == "Makefile"`, `.ext == ""`
          * Plik `.bashrc`: `.name == ".bashrc"`, `.ext == ""`
          * Plik `archive.tar.gz`: `.name == "archive.tar"`, `.ext == ".gz"`
      * `.fullname` -> zwraca typ `string` (pełna nazwa pliku z ewentualnym rozszerzeniem, np. `"raport.pdf"`).
      * `.path` -> zwraca typ `string` (pełna, bezwzględna i znormalizowana ścieżka dostępu - interpreter automatycznie rozwiązuje wszelkie symlinki oraz odniesienia względne typu . i .. w momencie tworzenia obiektu).
      * `.size` -> zwraca typ `int` (rozmiar pliku w bajtach).
      * `.is_dir` -> zwraca typ `bool`, w tym wypadku będzie to wartość `false`

   * **Obiekt jest katalogiem**
      * `.name` -> zwraca typ `string` (nazwa katalogu, np. `"home"`).
      * `.ext` -> zwraca typ `string` (zawsze zwraca pusty ciąg znaków `""`).
      * `.fullname` -> zwraca typ `string` (zwraca dokładnie to samo co `.name`).
      * `.path` -> zwraca typ `string` (pełna, bezwzględna ścieżka dostępu do katalogu, analogicznie jak w przypadku pliku).
      * `.size` -> zwraca typ `int` (zawsze zwraca wartość `0`; w celu optymalizacji interpreter nie wylicza rekurencyjnie wagi całej zawartości folderu podczas skanowania).
      * `.is_dir` -> zwraca typ `bool`, w tym wypadku będzie to wartość `true`

6. **`Fileset`**
   * Reprezentuje kolekcję unikalnych obiektów typu `File`. 
   * Architektonicznie jest to nieuporządkowany zbiór (realizowany pod spodem jako *Hash Set*). Nie posiada indeksów numerycznych, a kolejność elementów zwracanych podczas iteracji w pętli `foreach` nie jest z góry gwarantowana ani deterministyczna.
   * Zbiór nie dopuszcza duplikatów. Interpreter ocenia tożsamość obiektów wyłącznie na podstawie ich właściwości `.path`. Próba dodania do zbioru obiektu o ścieżce, która już w nim istnieje, zostanie zignorowana bez zgłaszania błędu.
   * Posiada jeden atrybut tylko do odczytu `.count` zwracający typ `int` (aktualna ilość elementów w zbiorze).

#### 2.2. Deklaracja, inicjalizacja, ponowne przypisanie i mutowalność
* Język nie dopuszcza deklaracji zmiennej bez jej natychmiastowej inicjalizacji. Zapobiega to błędom semantycznym związanym z użyciem niezainicjowanej pamięci.
    * *Poprawnie:* `int x = 5;`
    * *Niepoprawnie (Błąd składniowy):* `int x;`
* Jedynymi miejscami w języku, w których zmienna jest deklarowana bez jawnego użycia operatora przypisania `=`, są parametry w definicjach funkcji (np. `func(int a)`) oraz zmienne przechwytujące w bloku błędów (np. `catch(int err_code, string err_msg)`). W tych dwóch specyficznych przypadkach niejawnej inicjalizacji bezpiecznymi wartościami dokonuje sam interpreter w momencie wywołania.
* Zadeklarowanej zmiennej można wielokrotnie przypisywać nową wartość, pod warunkiem zachowania zgodności typu. Należy jednak pamiętać, że wszystkie obiekty w języku (zarówno typy proste, jak i złożone) są **niemutowalne**:
    * **Typy proste:** Operacja przypisania nowej wartości (np. `tekst = tekst + "a"`) polega na wygenerowaniu i powiązaniu zmiennej z zupełnie nowym obiektem w pamięci.
    * **Typy złożone:** Atrybuty obiektu `File` są tylko do odczytu. Operacje na zbiorach `Fileset` (użycie operatorów `+`, `-` oraz funkcji filtrujących) zawsze generują i zwracają nowy obiekt zbioru, pozostawiając oryginalne zbiory nienaruszone.
    * *Przykład:* ```
        int counter = 0;
        counter = counter + 1;      # Poprawne - zmienna 'counter' wskazuje teraz na nowy obiekt z wartością 1
        counter = "one";            # Błąd semantyczny - niezgodność typów
        ```
#### 2.3. Zasięg widoczności i przykrywanie zmiennych
* Czas życia i widoczność zmiennej są ograniczone do bloku kodu, w którym została zadeklarowana. Blok kodu wyznaczają nawiasy klamrowe `{ }`. Zmienne deklarowane poza jakimkolwiek blokiem są zmiennymi globalnymi całego skryptu.
    * *Przykład:*
        ```
        int x = 5;
        {
            int y = x - 2;              # Poprawne
        }
        y = 12;                         # Błąd semantyczny - użycie zmiennej poza blokiem kodu, w którym została zadeklarowana
        ```
* Język pozwala na deklarację zmiennej o takiej samej nazwie w bloku wewnętrznym, jaka istnieje już w bloku zewnętrznym.
    * Wewnątrz zagnieżdżonego bloku wszystkie odwołania do tej nazwy dotyczą **nowej** zmiennej (lokalnej dla tego bloku)
    * Po wyjściu z bloku wewnętrznego, oryginalna zmienna z bloku zewnętrznego odzyskuje swoją widoczność ze swoją niezmienioną wartością
    * *Przykład*
        ```
        int a = 10;
        if (a == 10) {
            int a = 20;                 # Przykrycie zmiennej
            print(to_string(a));        # Wypisane zostanie 20, czyli wartość zmiennej wewnętrznej
        }
        print(to_string(a));            # Wypisane zostanie 10, czyli wartość zmiennej zewnętrznej
        ```

#### 2.4. Komentarze
Język obsługuje komentarze jednolinijkowe rozpoczynające się od znaku `#`. Analizator leksykalny całkowicie ignoruje wszystkie znaki znajdujące się po `#`, aż do napotkania znaku nowej linii, nie przekazując ich do analizatora składniowego.

#### 2.5. Identyfikatory i zasady nazewnictwa

Nazwy zmiennych oraz funkcji podlegają rygorystycznym regułom. Naruszenie tych zasad jest wyłapywane przez interpreter na różnych etapach analizy kodu, w zależności od natury błędu:

* Identyfikator może składać się wyłącznie z małych i wielkich liter alfabetu angielskiego (`a-z`, `A-Z`), cyfr (`0-9`) oraz znaku podkreślenia (`_`). Użycie niedozwolonego znaku (np. `@`, `$`) skutkuje **błędem leksykalnym**.
* Identyfikator musi zaczynać się od litery. Rozpoczynanie nazwy od cyfry lub znaku podkreślenia jest zabronione i prowadzi do **błędu składniowego**.
* Maksymalna długość identyfikatora wynosi **255 znaków**.
* Język jest w pełni wrażliwy na wielkość liter. Zmienne `variable`, `Variable` oraz `VARIABLE` są traktowane przez interpreter jako trzy zupełnie niezależne identyfikatory.
* Identyfikator nie może być zarezerwowanym słowem kluczowym języka (np. `if`, `while`, `int`, `File`, `func`, `true`, `false`). Próba użycia słowa kluczowego jako nazwy generuje **błąd składniowy**.
* Ponadto, wszystkie nazwy **funkcji wbudowanych** (np. `print`, `scan_dir`, `to_int`, `delete_files`) znajdują się w chronionej przestrzeni nazw. Próba zadeklarowania zmiennej lub funkcji o takiej samej nazwie zostanie zablokowana przez analizator semantyczny i wygeneruje **błąd semantyczny** (Redefinition of built-in identifier).

---

### 3. Operatory i tabela konwersji typów

Język definiuje z góry określone, dopuszczalne kombinacje typów dla operatorów wieloargumentowych. Każda próba użycia operatora dla kombinacji typów niewymienionej w poniższej tabeli skutkuje błędem semantycznym (np. próba dodania `File + int`).

#### 3.1. Tabela operatorów dwuargumentowych

Wyrażenia arytmetyczne i logiczne mogą być grupowane za pomocą nawiasów okrągłych `( )`, co pozwala na wymuszenie niestandardowej kolejności obliczeń. W przypadku braku nawiasów, interpreter stosuje priorytety operatorów opisane w rozdziale **3.3**. 

Niezależnie od użytych typów liczbowych, próba dzielenia przez zero (`0` lub `0.0`) zawsze skutkuje natychmiastowym błędem czasu wykonania (`ArithmeticError`).

| Lewy operand | Operator(y) | Prawy operand | Typ wynikowy | Opis działania |
| :--- | :---: | :--- | :--- | :--- |
| `int` | `+`, `-`, `*`, `/` | `int` | `int` | Standardowa arytmetyka całkowitoliczbowa. |
| `float` | `+`, `-`, `*`, `/` | `float` | `float` | Arytmetyka zmiennoprzecinkowa. |
| `int` | `+`, `-`, `*`, `/` | `float` | `float` | Arytmetyka zmiennoprzecinkowa, niejawna promocja lewego operandu (`int`) do `float` przed operacją. |
| `float` | `+`, `-`, `*`, `/` | `int` | `float` | Arytmetyka zmiennoprzecinkowa, niejawna promocja prawego operandu (`int`) do `float` przed operacją. |
| `int` | `<`, `>`, `<=`, `>=`, `==`, `!=` | `int` | `bool` | Porównanie wartości całkowitoliczbowych. |
| `float` | `<`, `>`, `<=`, `>=`, `==`, `!=` | `float` | `bool` | Porównanie wartości zmiennoprzecinkowych. |
| `int` | `<`, `>`, `<=`, `>=`, `==`, `!=` | `float` | `bool` | Porównanie wartości zmiennoprzecinkowych, niejawna promocja lewego operandu (`int`) do `float` przed porównaniem. |
| `float` | `<`, `>`, `<=`, `>=`, `==`, `!=` | `int` | `bool` | Porównanie wartości zmiennoprzecinkowych, niejawna promocja prawego operandu (`int`) do `float` przed porównaniem. |
| `dowolny typ` | `&&`, `\|\|` | `dowolny typ` | `bool` | Koniunkcja (AND) i alternatywa (OR) logiczna. Interpreter niejawnie rzutuje operandy na typ `bool` przed dokonaniem ewaluacji |
| `string` | `+` | `string` | `string` | Konkatenacja dwóch ciągów znaków. |
| `string` | `==`, `!=` | `string` | `bool` | Sprawdzenie identyczności dwóch ciągów znaków. |
| `File` | `==`, `!=` | `File` | `bool` | Sprawdzenie tożsamości dwóch plików. Zwraca `true` dla `==` wyłącznie wtedy, gdy ich pełne ścieżki (`.path`) są identyczne. |
| `Fileset` | `==`, `!=` | `Fileset` | `bool` | Sprawdzenie identyczności dwóch zbiorów. Zwraca `true` dla `==` jeśli oba zbiory zawierają dokładnie te same obiekty, niezależnie od kolejności. |
| `Fileset` | `+` | `Fileset` | `Fileset` | Suma zbiorów (łączy dwie kolekcje obiektów, ignorując duplikaty). |
| `Fileset` | `-` | `Fileset` | `Fileset` | Różnica zbiorów (zwraca pliki z lewego zbioru, których nie ma w prawym). |
| `Fileset` | `+` | `File` | `Fileset` | Dodaje pojedynczy obiekt do zbioru (jeśli jeszcze w nim nie istnieje). |
| `File` | `+` | `Fileset` | `Fileset` | Dodaje pojedynczy obiekt do zbioru (przemienność operatora `+`). |
| `Fileset` | `-` | `File` | `Fileset` | Usuwa wskazany obiekt ze zbioru (jeśli w nim istnieje). |

#### 3.2. Operatory jednoargumentowe
* `-` (Negacja arytmetyczna): Dostępna dla typów `int` oraz `float`.
* `!` (Negacja logiczna): : Dostępna dla **dowolnego typu**. Interpreter najpierw ewaluuje wartość argumentu do typu bool, a następnie odwraca jej stan - zamienia true na false i odwrotnie (na przykład !"" zwróci `true`, natomiast !file zwróci `false`).

#### 3.3. Hierarchia i priorytety operatorów

Kolejność wykonywania operacji w przypadku braku nawiasów grupujących jest ściśle zdefiniowana przez poniższą tabelę priorytetów. Poziom 1 oznacza najwyższy priorytet (operacje wykonywane w pierwszej kolejności). Kolumna "Łączność" definiuje kierunek ewaluacji w przypadku wystąpienia kilku operatorów o tym samym priorytecie obok siebie.

| Priorytet | Operator(y) | Opis | Łączność |
| :---: | :--- | :--- | :--- |
| **1** | `( )`, `.` | Nawiasy grupujące, wywołanie funkcji, dostęp do właściwości obiektu (np. `file.size`) | Lewostronna |
| **2** | `-`, `!` | Operatory jednoargumentowe | Prawostronna |
| **3** | `*`, `/` | Mnożenie i dzielenie | Lewostronna |
| **4** | `+`, `-` | Dodawanie, odejmowanie, konkatenacja stringów, operacje na zbiorach (`Fileset`) | Lewostronna |
| **5** | `<`, `<=`, `>`, `>=` | Operatory relacyjne | Niełączne |
| **6** | `==`, `!=` | Operatory porównania | Niełączne |
| **7** | `&&` | Koniunkcja logiczna | Lewostronna |
| **8** | `\|\|` | Alternatywa logiczna | Lewostronna |
| **9** | `=` | Przypisanie wartości do zmiennej | Prawostronna |

*Przykłady:s*
* **Łączność lewostronna:** Operacje są grupowane od lewej do prawej. 
  Dla wyrażenia `10 - 4 - 2`, interpreter zewaluuje je jako `(10 - 4) - 2`, co da wynik `4`. 
  
* **Łączność prawostronna:** Operacje są grupowane od prawej do lewej. 
  W przypadku kaskadowego przypisania `a = b = c = 5;`, interpreter najpierw przypisze `5` do `c`, następnie wartość `c` do `b`, a na końcu wartość `b` do `a`.
  Podobnie dla operatorów jednoargumentowych: `!!true` zostanie zewaluowane od prawej strony jako `!(!true)`, co ostatecznie zwróci `true`.

* **Brak łączności (Niełączne):** Oznacza, że danego operatora nie można użyć kaskadowo w tym samym wyrażeniu bez jawnego użycia nawiasów lub operatorów logicznych.
  * *Błąd:* `a < b < c`
  * *Prawidłowe użycie:* `a < b && b < c`

#### 3.4. Rzutowanie jawne
Język udostępnia zestaw wbudowanych funkcji dokonujących jawnej konwersji. Jeśli konwersja ze `string` na typ liczbowy się nie powiedzie (np. podano nieliczbowy ciąg znaków), interpreter natychmiast przerwie działanie i zgłosi błąd czasu wykonania (`ValueError`).
* `to_string(argument)` – konwertuje `int`, `float` lub `bool` na reprezentację tekstową (`string`).
* `to_int(argument)` – konwertuje:
    * `float` na `int` (odcięcie części ułamkowej, bez zaokrąglania).
    * `string` na `int` (jeśli ciąg znaków zawiera poprawną liczbę całkowitą).
* `to_float(argument)` – konwertuje:
    * `string` na `float` (jeśli ciąg znaków reprezentuje poprawną liczbę, np. `"3.14"`).
    * `int` na `float` (dodaje część ułamkową `.0`).
* `to_bool(argument)` – konwertuje:
    * `int` oraz `float` na `bool` (wartości `0` i `0.0` ewaluują do `false`, każda inna wartość do `true`).
    * `string` na `bool` (pusty ciąg znaków `""` to `false`, każdy inny tekst to `true`).
    * `Fileset` na `bool` (pusty zbiór plików, czyli `.count == 0`, to `false`, zbiór zawierający minimum jeden plik to `true`).

---

### 4. Funkcje

Język pozwala na definiowanie własnych podprogramów w postaci funkcji. Ze względu na silne i statyczne typowanie, każda funkcja musi jawnie określać typy przyjmowanych argumentów oraz typ zwracanej wartości (lub typ `void`, jeśli nie zwraca żadnej wartości).

#### 4.1. Deklaracja i wywoływanie
Definicja funkcji rozpoczyna się od słowa kluczowego `func`, po którym następuje unikalna nazwa funkcji, lista parametrów w nawiasach okrągłych oraz typ zwracany poprzedzony znakiem strzałki `->`. Ciało funkcji znajduje się w nawiasach klamrowych. Funkcja niebędąca typu `void` musi zakończyć się instrukcją `return` zwracającą wartość zgodną z deklaracją.

* *Przykład:*
    ```
    func sum(int a, int b) -> int {
        int result = a + b;
        return result;
    }
    
    int calculations = sum(5, 10);
    ```

W przypadku funkcji typu `void`, instrukcja zwrotu na końcu bloku nie jest wymagana. Programista może jednak w dowolnym miejscu ciała funkcji `void` użyć pustej instrukcji `return`, aby natychmiastowo przerwać jej wykonywanie i wrócić do miejsca wywołania.

* *Przykład*
    ```
    func print_file_info(File f) -> void {
        if (f.is_dir) {
            print("Obiekt jest katalogiem.");
            return; 
        }
        
        print("Nazwa pliku: " + f.fullname);
        print("Rozmiar: " + to_string(f.size) + " bajtów");
    }
    ```

#### 4.2. Przekazywanie argumentów
Ze względu na optymalizację pamięci oraz bezpieczeństwo danych, język różnicuje sposób przekazywania argumentów do funkcji w zależności od ich typu:
* **Przekazywanie przez wartość:** Typy proste (`int`, `float`, `bool`, `string`) są zawsze kopiowane.
* **Przekazywanie przez referencję:** Zmienne typu `Fileset` oraz `File` są przekazywane przez referencję. Ponieważ wszystkie typy w języku są niemutowalne, mechanizm ten stosowany jest wyłącznie w celach optymalizacyjnych - zapobiega to kosztownemu i zbędnemu kopiowaniu dużych zbiorów w pamięci operacyjnej podczas wywoływania podprogramów. Operacja "modyfikująca" argument typu `Fileset` wewnątrz funkcji (np. dodanie pliku) wygeneruje w pamięci zupełnie nowy obiekt, a co za tym idzie, **nie wpłynie** na stan oryginalnego zbioru w zasięgu wywołującym.

#### 4.3. Rekurencja
Język wspiera rekurencję, pozwalając funkcji na wywoływanie samej siebie wewnątrz własnego bloku kodu. Aby jednak zabezpieczyć środowisko przed zawieszeniem się w nieskończonej pętli lub przepełnieniem stosu wywołań, interpreter posiada wbudowany limit maksymalnej głębokości rekurencji (domyślnie 1000 zagnieżdżonych wywołań). 
Próba przekroczenia tego limitu skutkuje natychmiastowym przerwaniem działania skryptu i zgłoszeniem błędu czasu wykonania (`LimitExceeded`).

#### 4.4. Przeciążanie i parametry domyślne
Język **nie** wspiera przeciążania funkcji. W danym skrypcie nazwa funkcji musi być unikalna. Analizator semantyczny potraktuje próbę stworzenia dwóch funkcji o tej samej nazwie jako błąd.

Aby jednak zrekompensować ten brak i zapewnić elastyczność, język obsługuje **argumenty opcjonalne z wartościami domyślnymi**.
* Parametry opcjonalne muszą znajdować się na samym końcu listy argumentów w definicji funkcji. 
* Jeśli podczas wywołania funkcji programista pominie argument opcjonalny, interpreter automatycznie podstawi jego domyślną wartość.
* *Przykład:*
    ```
    func scan(string path, bool count_hidden_files = false) -> Fileset {
        # Ciało funkcji
    }
    
    # Poprawne wywołania tej samej funkcji:
    Fileset f1 = scan("/home/user/documents");         # Użyje count_hidden_files = false
    Fileset f2 = scan("/home/user", true);             # Jawnie nadpisze wartość na true
    ```

---

### 5. Funkcje wbudowane

Język dostarcza zestaw wbudowanych funkcji zaimplementowanych bezpośrednio w interpreterze, które umożliwiają interakcję z systemem operacyjnym oraz zarządzanie plikami. Próba wywołania tych funkcji z niepoprawną ścieżką lub brakiem uprawnień systemu operacyjnego skutkuje natychmiastowym przerwaniem działania i zgłoszeniem odpowiedniego błędu czasu wykonania.

#### 5.1. Operacje wejścia/wyjścia

* `print(string message) -> void`
    * Wypisuje podany ciąg znaków na standardowe wyjście, dodając na końcu znak nowej linii.
* `input(string prompt = "") -> string`
    * Zatrzymuje wykonywanie skryptu i oczekuje na wprowadzenie tekstu przez użytkownika ze standardowego wejścia (aż do wciśnięcia klawisza Enter). 
    * Opcjonalny parametr `prompt` pozwala na wyświetlenie ciągu znaków (np. `"Podaj ścieżkę: "`) przed oczekiwaniem na wpis.
    * Funkcja zawsze zwraca wprowadzony ciąg znaków jako `string`. Aby wczytać liczbę, programista musi użyć jawnego rzutowania, np.: `int limit = to_int(input("Podaj limit plików: "));`

#### 5.2. Operacje na obiektach typu File

* `get_file(string path) -> File`
    * Zwraca obiekt `File` będący snapshotem pliku lub katalogu pod wskazaną ścieżką. Jeśli podana ścieżka nie istnieje, interpreter rzuca natychmiastowy błąd czasu wykonania.
* `delete_file(File target) -> void`
    * Usuwa z dysku pojedynczy, wskazany plik (lub rekurencyjnie katalog).
* `copy_file(File target, string dest_dir) -> void`
    * Kopiuje wskazany plik do podanego katalogu docelowego.
* `move_file(File target, string dest_dir) -> void`
    * Przenosi wskazany plik do podanego katalogu docelowego.

#### 5.3. Skanowanie i zarządzanie zbiorem

* `scan_dir(string path, int max_depth = 0) -> Fileset`
    * Skanuje katalog pod podaną ścieżką `path` i zwraca obiekt `Fileset` zawierający reprezentację znalezionych w nim plików i podkatalogów.
    * Parametr opcjonalny `max_depth` określa maksymalną głębokość przeszukiwania podkatalogów:
        * `0` (domyślnie): skanuje pliki i foldery wyłącznie w bezpośrednio podanej ścieżce (bez wchodzenia do podkatalogów).
        * `> 0`: określa ile poziomów podkatalogów funkcja ma przeszukać (np. `1` oznacza wejście tylko jeden poziom w dół).
        * `-1`: oznacza brak limitu głębokości (pełne, rekursywne przeszukanie całego drzewa katalogów).
* `filter_dirs(Fileset target_set) -> Fileset`
    * Zwraca nowy zbiór zawierający wyłącznie te obiekty ze zbioru źródłowego, które są katalogami (`.is_dir == true`).
* `filter_by_name(Fileset target_set, string phrase) -> Fileset`
    * Zwraca nowy zbiór zawierający tylko te obiekty, których nazwa bazowa (`.name`) zawiera podaną frazę `phrase`. Dotyczy to zarówno plików, jak i katalogów.
* `filter_by_ext(Fileset target_set, string extension) -> Fileset`
    * Zwraca nowy zbiór zawierający wyłącznie obiekty, których rozszerzenie (`.ext`) jest dokładnie równe podanemu ciągowi znaków (np. `".pdf"`).
* `filter_by_size(Fileset target_set, int min_bytes, int max_bytes = -1) -> Fileset`
    * Zwraca zbiór obiektów, których rozmiar w bajtach jest większy bądź równy `min_bytes`. Jeśli podano `max_bytes`, rozmiar musi być również mniejszy bądź równy tej wartości.

#### 5.4. Fizyczne operacje na plikach i katalogach

* `copy_files(Fileset target_set, string destination_path) -> void`
    * Kopiuje wszystkie obiekty ze zbioru `target_set` do fizycznego folderu wskazanego w `destination_path`. Jeśli w zbiorze znajduje się katalog, jest on kopiowany rekurencyjnie (wraz z całą swoją zawartością). Jeśli folder docelowy nie istnieje, zostanie utworzony.
* `move_files(Fileset target_set, string destination_path) -> void`
    * Działa analogicznie do `copy_files`, ale po udanym skopiowaniu fizycznie usuwa oryginalne obiekty z ich źródłowych lokalizacji.
* `delete_files(Fileset target_set) -> void`
    * Bezpowrotnie usuwa z dysku wszystkie obiekty wchodzące w skład podanego zbioru `target_set`. W przypadku, gdy obiektem jest katalog, usuwany jest on rekurencyjnie wraz z całą zawartością.
* `create_dir(string path) -> void`
    * Tworzy nowy, pusty folder pod wskazaną ścieżką `path`. Jeśli ścieżka zawiera nieistniejące katalogi nadrzędne, zostaną one również utworzone (odpowiednik `mkdir -p` w systemach Unix).
* `delete_dir(string path) -> void`
    * Bezpowrotnie usuwa folder pod wskazaną ścieżką wraz z całą jego zawartością. Stanowi wygodną alternatywę dla `delete_files`, gdy chcemy usunąć konkretny katalog bez konieczności wcześniejszego skanowania go do obiektu `Fileset`.
* `rename_file(string path, string new_name) -> void`
    * Zmienia nazwę pliku lub katalogu znajdującego się pod wskazaną ścieżką `path` na nową nazwę `new_name` (przyjmuje wyłącznie nową nazwę bazową z rozszerzeniem, bez ścieżki nadrzędnej). W celu ochrony przed przypadkową utratą danych, jeśli w danym katalogu istnieje już plik lub folder o nazwie `new_name`, interpreter przerywa operację i zgłasza błąd czasu wykonania `IOError`.

**Uwaga:** Należy pamiętać, że standardowe systemy plików POSIX nie wspierają transakcyjności dla operacji masowych. Z tego powodu funkcje operujące na zbiorach wykonują się sekwencyjnie i **nie są atomowe**. Jeśli operacja na zbiorze 100 plików powiedzie się dla pierwszych 50, a przy 51. wystąpi błąd (np. brak miejsca na dysku), interpreter natychmiast przerwie dalsze działanie pętli i rzuci `IOError`. Pliki, które zostały już pomyślnie przetworzone przed wystąpieniem błędu, pozostaną w swoim nowym stanie.

---

### 6. Instrukcje sterujące

#### 6.1. Instrukcja warunkowa `if`
Pozwala na warunkowe wykonanie bloku kodu. Obsługuje również bloki `else if` dla alternatywnych warunków oraz blok `else` dla przypadku domyślnego.

* *Przykład (if / else):*
    ```
    Fileset pdfs = scan_dir("/home/user/documents");
    
    # Niejawne rzutowanie Fileset na bool (sprawdzenie czy zbiór nie jest pusty)
    if (pdfs) {
        print("Znaleziono raporty. Kopiowanie...");
        copy_files(pdfs, "/mnt/backup/documents");
    } else {
        print("Brak raportów w folderze.");
    }
    ```
* *Przykład (else if):*
    ```
    Fileset logs = scan_dir("/var/log");
    int log_count = logs.count;
    
    if (log_count > 1000) {
        print("Przekroczono limit logów!");
        # ...
    } else if (log_count > 500) {
        print("Ostrzeżenie: Zbliżasz się do limitu logów.");
    } else {
        print("Liczba logów w normie.");
    }
    ```

#### 6.2. Pętla `while`
Wykonuje blok kodu tak długo, jak długo podany warunek ewaluuje do `true`.
* *Przykład:*
    ```
    Fileset temp_files = scan_dir("/tmp");
    bool valid_input = false;
    
    while (!valid_input) {
        string answer = input("Znaleziono pliki tymczasowe. Usunąć? (tak/nie): ");
        
        if (answer == "tak") {
            delete_files(temp_files);
            print("Pliki zostały usunięte.");
            valid_input = true;
        } else if (answer == "nie") {
            print("Operacja została anulowana.");
            valid_input = true;
        } else {
            print("Nierozpoznana komenda. Wpisz \"tak\" lub \"nie\".");
        }
    }
    ```

#### 6.3. Pętla `foreach`
Dedykowana, bezpieczna pętla do iterowania po obiektach wewnątrz typu `Fileset`. Pętla gwarantuje, że typem pojedynczego elementu wyciąganego ze zbioru jest zawsze obiekt `File`.
* *Przykład:*
    ```
    Fileset images = scan_dir("/home/user/Pictures");
    
    foreach (File img in images) {
        print("Przetwarzam obraz: " + img.fullname);
        print("Rozmiar: " + to_string(img.size) + " bajtów");
    }
    ```

#### 6.4. Instrukcje skoku (`break`, `continue`)
Język wspiera instrukcje pozwalające na modyfikację standardowego przepływu wewnątrz pętli `while` oraz `foreach`. Próba użycia tych słów kluczowych poza ciałem jakiejkolwiek pętli zostanie natychmiast wyłapana przez analizator semantyczny jako błąd.

* **`break`**: Natychmiast przerywa działanie całej (najbardziej zagnieżdżonej) pętli. Wykonywanie programu jest wznawiane od pierwszej instrukcji znajdującej się bezpośrednio za blokiem pętli.
    * *Przykład:*
        ```
        Fileset project_files = scan_dir("/home/user/project", -1);
        bool requires_cleanup = false;
        
        foreach (File file in project_files) {
            if (file.ext == ".tmp" || file.ext == ".bak") {
                requires_cleanup = true;
                break;
            }
        }
        
        if (requires_cleanup) {
            print("Wykryto pliki śmieci w projekcie.");
        }
        ```

* **`continue`**: Przerywa jedynie bieżącą iterację pętli i natychmiast wymusza przejście do następnej. W przypadku pętli `while` następuje ponowna ewaluacja warunku, a w pętli `foreach` - pobranie kolejnego elementu ze zbioru.
    * *Przykład:*
        ```
        Fileset items = scan_dir("/home/user/data", 0);
        
        foreach (File f in items) {
            if (f.is_dir) {
                continue;
            }
            
            print("Przetwarzanie pliku: " + f.fullname);
            # ... 
        }
        ```

#### 6.5. Blok `try/catch`
Mechanizm pozwalający na przechwytywanie i obsługę błędów czasu wykonania bez przerywania działania całego skryptu. 
* Jeśli wewnątrz bloku `try` wystąpi błąd, wykonywanie tego bloku jest natychmiast przerywane, a sterowanie przechodzi do bloku `catch`. 
* Blok `catch` wymaga zadeklarowania **dwóch zmiennych lokalnych**: numerycznego kodu błędu (`int`) oraz komunikatu tekstowego (`string`), np. `catch (int err_code, string err_msg)`. Stanowi to wyjątek od opisanej w rozdziale 2.2 reguły obowiązkowej inicjalizacji - interpreter automatycznie i niejawnie wstrzyknie do nich wartości błędu rzuconego przez blok `try`. Zmienne te są widoczne tylko wewnątrz bloku `catch`.
* Mechanizm `try/catch` przechwytuje **wyłącznie** błędy czasu wykonania. Błędy leksykalne, składniowe i semantyczne zawsze przerywają kompilację.

* *Przykład:*
    ```
    try {
        Fileset old_configs = scan_dir("/etc/app/config");
        delete_files(old_configs);
        print("Pliki zostały pomyślnie usunięte");
    } catch (int err_code, string err_msg) {
        if (err_code == 2) {
            print("Błąd: Brak uprawnień.");
        } else if (err_code == 3) {
            print("Błąd: Folder nie istnieje lub plik jest zablokowany.");
        } else {
            print("Wystąpił nieoczekiwany błąd: " + err_msg);
        }
    }
    ```

---

### 7. Obsługa błędów

Proces analizy i wykonywania skryptu w języku został podzielony na fazy. Język stosuje strategię **akumulacji błędów** na etapach przed uruchomieniem programu, co pozwala na zwrócenie programiście listy kilku błędów w jednym przebiegu analizatora.

* **Fazy analizy (Leksykalna, Składniowa, Semantyczna):** W przypadku napotkania błędu na tych etapach, interpreter loguje go, pomija kod do najbliższego bezpiecznego tokenu, np. klamry lub średnika i kontynuuje sprawdzanie reszty pliku. Aby uniknąć kaskadowego zalewu fałszywych błędów wynikających z jednej usterki, interpreter przerywa analizę po napotkaniu **10 błędów**. Skrypt, w którym wykryto choć jeden błąd w tych fazach, nie przejdzie do fazy wykonania.
* **Faza wykonania:** Podczas fizycznego wykonywania skryptu każdy nieobsłużony przez blok `try catch` błąd natychmiastowo i bezwarunkowo przerywa działanie programu, aby uniknąć nieprzewidywalnego zachowania systemu plików.

Komunikaty o błędach zgłaszane przez interpreter na standardowe wyjście (stderr) są ustandaryzowane i zawsze wskazują dokładną lokalizację problemu.

#### 7.1. Błędy leksykalne
Wykrywane przez Lexer, gdy ciąg znaków nie pasuje do żadnego zdefiniowanego tokenu.
* *Przykład błędu:* Niezamknięty cudzysłów.
* *Przykładowy komunikat:* `[Lexical Error] Line 12, Column 15: Unclosed string literal.`

#### 7.2. Błędy składniowe
Wykrywane przez Parser, gdy ułożenie tokenów narusza gramatykę EBNF języka.
* *Przykład błędu:* Brakujący nawias zamykający w instrukcji `if`.
* *Przykładowy komunikat:* `[Syntax Error] Line 4, Column 30: Expected ')', but found '{'.`

#### 7.3. Błędy semantyczne
Wykrywane podczas budowania i analizy drzewa składniowego (AST). Składnia jest poprawna, ale kod narusza zasady logiki języka.
* *Przykłady błędów:* Niezgodność typów w operacji dodawania, użycie niezadeklarowanej zmiennej, czy próba użycia instrukcji `break` poza pętlą.
* *Przykładowe komunikaty:*
  * `[Semantic Error] Line 22, Column 5: Type mismatch. Cannot apply operator '+' to types 'Fileset' and 'int'.`
  * `[Semantic Error] Line 8, Column 1: Redefinition of built-in identifier 'print'.`
  * `[Semantic Error] Line 30, Column 9: 'break' statement must be inside a loop.`

#### 7.4. Błędy czasu wykonania
Wykrywane w trakcie ewaluacji poprawnie skompilowanego drzewa AST. Są to jedyne błędy, które mogą zostać przechwycone przez instrukcję `try/catch`. Jeśli wystąpią poza blokiem `try`, bezwarunkowo przerywają działanie programu.

Język standaryzuje błędy czasu wykonania za pomocą 6 głównych kodów:

| Kod | Typ błędu | Kiedy występuje? |
| :---: | :--- | :--- |
| **`1`** | `ValueError` | Podano nieprawidłowe dane do funkcji, np. nieudane rzutowanie typu (`to_int("abc")`), podanie niedozwolonych znaków w nazwie pliku. |
| **`2`** | `PermissionError` | Próba modyfikacji, usunięcia lub odczytu pliku/katalogu bez odpowiednich uprawnień systemu operacyjnego. |
| **`3`** | `IOError` | M.in. brak wolnego miejsca na dysku, ścieżka źródłowa nie istnieje, plik jest zablokowany przez inny proces, lub ścieżka docelowa jest już zajęta. |
| **`4`** | `LimitExceeded` | Osiągnięcie maksymalnej głębokości rekurencji (domyślnie 1000). |
| **`5`** | `ArithmeticError` | Przepełnienie zakresu zmiennej (Overflow) lub próba dzielenia przez zero. |
| **`99`** | `UnknownError` | Pozostałe błędy. |

*Przykładowe komunikaty:*
* `[Runtime Error] (Code 5: ArithmeticError) Line 45: Division by zero.`
* `[Runtime Error] (Code 2: PermissionError) Line 19: Permission denied for '/root/config'.`
* `[Runtime Error] (Code 1: ValueError) Line 52: Invalid cast. Cannot convert string "abc" to int.`

---

### 8. Struktura programu, uruchomienie i wejście/wyjście

Język **nie wymaga definiowania głównej funkcji `main`**. 
* Wykonywanie programu rozpoczyna się od pierwszej globalnej instrukcji napotkanej w pliku i postępuje sekwencyjnie z góry na dół. 
* Plik źródłowy może zawierać dowolną mieszankę definicji funkcji oraz instrukcji globalnych. Zgodnie z zasadą sekwencyjnego wykonywania kodu, funkcja musi zostać zdefiniowana w pliku powyżej miejsca, w którym następuje jej pierwsze wywołanie. W przeciwnym razie analizator semantyczny zgłosi błąd użycia nieznanego identyfikatora.

**Sposób uruchomienia**
Interpreter jest aplikacją konsolową. Programy mogą być odczytywane bezpośrednio ze strumienia wejściowego lub z zapisanych plików tekstowych z rozszerzeniem `.loon`.

*Przykłady:*
* Wykonanie skryptu z pliku: 
  `python interpreter.py skrypt.loon`
* Przekazanie kodu źródłowego przez strumień wejściowy (pipe): 
  `echo "print(\"Hello, World!\");" | python interpreter.py`

**Wejście / Wyjście:**
* Głównym i podstawowym źródłem kodu źródłowego dla analizatora leksykalnego jest standardowy strumień znaków (`stdin`). W przypadku podania ścieżki do pliku jako argumentu, interpreter otwiera plik i kieruje jego zawartość do głównego strumienia przetwarzania. 
* W trakcie działania programu, interakcja z użytkownikiem realizowana jest za pomocą funkcji wbudowanej `input()`, która odczytuje dane wejściowe z klawiatury również poprzez `stdin`.
* **Uwaga:** Należy pamiętać, że funkcja `input()` współdzieli strumień `stdin` z mechanizmem wczytywania kodu źródłowego. W przypadku uruchomienia skryptu w trybie potoku (np. `echo "input();" | python interpreter.py`), strumień `stdin` zostaje wyczerpany i zamknięty natychmiast po przekazaniu kodu do interpretera. Wywołanie `input()` w takim kontekście napotka znak końca pliku (EOF) i wygeneruje natychmiastowy błąd czasu wykonania. Z tego powodu **skrypty wymagające interakcji z użytkownikiem muszą być uruchamiane z plików źródłowych (`.loon`)**, co pozwala zachować `stdin` wyłącznie dla danych wprowadzanych z klawiatury.
* Standardowe komunikaty tekstowe generowane przez skrypt wysyłane są na standardowy strumień wyjścia (`stdout`). Wszelkie komunikaty o błędach kierowane są na oddzielny strumień błędów (`stderr`).

---

### 9. Formalna specyfikacja języka

Specyfikacja gramatyki została podzielona na dwie warstwy: poziom leksyki oraz poziom składni. Do zapisu obydwu poziomów wykorzystano notację EBNF. 

#### 9.1. Poziom leksyki

Poniższe produkcje definiują tokeny rozpoznawane przez analizator leksykalny. Białe znaki (spacje, tabulacje, znaki nowej linii) są przez lekser ignorowane, z wyjątkiem ich występowania wewnątrz ciągów tekstowych.

```ebnf
identifier      = letter, { letter | digit | "_" } ;

int_literal     = "0" | (non_zero_digit, { digit }) ;
float_literal   = int_literal, ".", digit, { digit } ;
bool_literal    = "true" | "false" ;
string_literal  = '"', { string_char }, '"' ;

type            = "int" | "float" | "bool" | "string" 
                | "File" | "Fileset" | "void" ;

keyword         = "if" | "else" | "while" | "foreach" | "in" 
                | "break" | "continue" | "try" | "catch" 
                | "func" | "return" ;

operator        = "+" | "-" | "*" | "/" | "==" | "!=" | "="
                | "<" | "<=" | ">" | ">=" | "&&" | "||" | "!" ;

punctuation     = "(" | ")" | "{" | "}" | "," | ";" | "." | "->" ;

comment         = "#", { ? any UTF-8 character except newline ? } ;

string_char     = escape_char | ? any UTF-8 character except '"' and newline ? ;
escape_char     = '\"' | '\\' | '\n' | '\t' ;

digit           = "0" | non_zero_digit ;
non_zero_digit  = "1" | "2" | "3" | "4" | "5" | "6" | "7" | "8" | "9" ;
letter          = "[a-z]" | "[A-Z]" ;
```

#### 9.2. Poziom składni

Poniższe produkcje definiują gramatykę bezkontekstową języka, wykorzystywaną przez analizator składniowy do budowy drzewa AST.

```ebnf
program          = { statement | function_def } ;

function_def     = "func", identifier, "(", [ parameters ], ")", "->", type, block ;
parameters       = parameter, { ",", parameter } ;
parameter        = type, identifier, [ "=", expression ] ;

block            = "{", { statement }, "}" ;

statement        = block
                 | if_stmt
                 | while_stmt
                 | foreach_stmt
                 | try_catch_stmt
                 | return_stmt
                 | break_stmt
                 | continue_stmt
                 | declaration_stmt
                 | assignment_stmt
                 | expression_stmt ;

if_stmt          = "if", "(", expression, ")", block, 
                   { "else", "if", "(", expression, ")", block }, 
                   [ "else", block ] ;
                   
while_stmt       = "while", "(", expression, ")", block ;

foreach_stmt     = "foreach", "(", type, identifier, "in", expression, ")", block ;

try_catch_stmt   = "try", block, "catch", "(", "int", identifier, ",", "string", identifier, ")", block ;

return_stmt      = "return", [ expression ], ";" ;
break_stmt       = "break", ";" ;
continue_stmt    = "continue", ";" ;

declaration_stmt = type, identifier, "=", expression, ";" ;
assignment_stmt  = assignment, ";" ;
assignment       = postfix, "=", ( assignment | expression ) ;
expression_stmt  = expression, ";" ;

expression       = logic_or ;
logic_or         = logic_and,      { "||", logic_and } ;
logic_and        = equality,       { "&&", equality } ;
equality         = relational,     [ ("==" | "!="), relational ] ;
relational       = additive,       [ ("<" | "<=" | ">" | ">="), additive ] ;
additive         = multiplicative, { ("+" | "-"), multiplicative } ;
multiplicative   = unary,          { ("*" | "/"), unary } ;
unary            = { "-" | "!" }, postfix ;

postfix          = primary, { ( ".", identifier ) | ( "(", [ arguments ], ")" ) } ;

primary          = literal
                 | "(", expression, ")"
                 | identifier ;

arguments        = expression, { ",", expression } ;

literal          = int_literal 
                 | float_literal 
                 | bool_literal 
                 | string_literal ;
```

#### 9.3. Przykładowy skrypt

```
func log_event(string msg, int level = 1) -> void {
    if (level >= 2) {
        print("[CRITICAL] " + msg);
    } else {
        print("[INFO] " + msg);
    }
}

# Głównym zadaniem tej funkcji jest pokazanie, że rekurencja jest obsługiwana zgodnie 
# z wymaganiami, jednak nie ma ona w tym wypadku za dużo sensu programistycznego

func check_depth(int current) -> int {
    if (current <= 0) { return 0; }
    return 1 + check_depth(current - 1);
}

func cleanup_logs(string path) -> bool {
    try {
        Fileset logs = scan_dir(path, 0);
        Fileset old_logs = filter_by_name(logs, "old_");
        
        # total służy do demonstracji, że wielokrotne przypisanie działa
        int total = 0;
        int deleted = total = old_logs.count;

        foreach (File f in old_logs) {
            if (f.size < 1024) {
                delete_file(f);
            }
        }
        
        log_event("Oczyszczono " + to_string(deleted) + " logów.", 1);
        return true;

    } catch (int code, string msg) {
        log_event("Błąd krytyczny: " + msg, 2);
        return false;
    }
}

string target = "/var/log/app";
bool success = cleanup_logs(target);

if (!success) {
    print("Proces zakończony niepowodzeniem.");
}
```

---

### 10. Architektura i sposób realizacji

Interpreter języka Loon został zaprojektowany w oparciu o architekturę potokową - kod przechodzi przez każdy kolejny moduł, co pozwala na oddzielenie jego analizy od fizycznego wykonania.

1. **Czytnik strumienia (Stream Reader):** Odpowiada za dostarczanie lekserowi znaków UTF-8 wraz z ich pełną lokalizacją. Czytnik śledzi jednocześnie trzy parametry: indeks bezwzględny (offset od początku strumienia) oraz współrzędne czytelne dla człowieka (numer wiersza i kolumny). Implementuje mechanizm "lookahead", niezbędny do rozpoznawania operatorów złożonych.
2. **Analizator leksykalny (Lexer):** Realizuje proces leniwej tokenizacji, wykorzystuje zasadę Maximal Munch. Produkuje obiekty klasy Token, które przechowują typ, wartość oraz precyzyjną lokalizację (linia/kolumna).
3. **Analizator składniowy (Parser):** Przetwarza strumień tokenów zgodnie z gramatyką EBNF i buduje AST. Stosuje mechanizm akumulacji błędów, pozwalający na kontynuowanie analizy po napotkaniu usterki składniowej.
4. **Analizator semantyczny:** Moduł weryfikujący "sens" programu. Sprawdza zgodność typów, poprawność deklaracji w zasięgach oraz waliduje reguły L-Value (blokada przypisań do wyników funkcji lub właściwości tylko do odczytu).
5. **Interpreter (Visitor):** Odpowiada za fizyczne wykonanie skryptu. Przechodzi po węzłach drzewa AST wykorzystując wzorzec projektowy Visitor oraz wykonuje logikę zawartą w węzłach wywołując odpowiednie akcje w środowisku uruchomieniowym. 

---

### 11. Struktury danych i formy pośrednie

W procesie przetwarzania i wykonywania kodu, interpreter wykorzystuje następujące struktury danych:

1. **Abstrakcyjne Drzewo Składniowe (AST)** Jest to kluczowa struktura danych w systemie. Parser zamienia liniowy strumień tokenów na drzewo, gdzie każdy węzeł jest obiektem reprezentującym instrukcję (np. `WhileNode`, `IfNode`) lub wyrażenie (np. `BinaryOpNode`).
2. **Tablica Symboli:** Struktura oparta na stosie słowników (Hash Maps). Przechowuje informacje o zadeklarowanych zmiennych i funkcjach w danym zasięgu. Pozwala na szybkie wyszukiwanie wartości oraz realizację mechanizmu przysłaniania zmiennych.
3. **Token:** Podstawowa struktura leksykalna. Przechowuje typ jednostki (np. `KEYWORD`), jej wartość tekstową oraz trzy parametry lokalizacji (offset, linia, kolumna), co umożliwia precyzyjne wskazywanie miejsca błędu.
4. **Zbiory Fileset:** Wewnętrznie implementowane jako natywne zbiory ścieżek bezwzględnych. Gwarantuje to unikalność plików w kolekcji oraz wysoką wydajność operacji matematycznych na zbiorach.

---

### 12. Sposób testowania

1. **Testy jednostkowe:** 
   * Testowanie Lexera pod kątem poprawnego dzielenia trudnych ciągów znaków na tokeny.
   * Testowanie odwzorowania reguł EBNF w Parserze.
2. **Testy negatywne:** 
   * Przygotowanie bazy błędnych skryptów (niepoprawne typy, brak klamer, wywołania nieistniejących funkcji) w celu weryfikacji komunikatów o błędach i mechanizmu akumulacji błędów.
3. **Testy integracyjne:** 
   * Uruchamianie kompletnych skryptów .loon na przygotowanym środowisku testowym.
   * Porównywanie stanu fizycznego katalogów i plików przed i po uruchomieniu skryptu.
   * Weryfikacja kodów błędów czasu wykonania przy braku uprawnień lub braku miejsca na dysku.
