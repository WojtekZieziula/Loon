### Wstęp

**Loon** jest skryptowym językiem programowania zaprojektowanym w celu ułatwienia i automatyzacji zadań związanych z zarządzaniem fizycznym systemem plików i katalogów. Łączy on uniwersalność klasycznych konstrukcji programistycznych z niestandardowymi typami danych, dedykowanymi stricte do operacji dyskowych. Dzięki rygorystycznemu systemowi typów oraz traktowaniu danych jako niemutowalnych zbiorów, język ten uodparnia skrypty na typowe błędy spotykane w klasycznych językach powłoki, takie jak użycie niezainicjowanych zmiennych czy kontynuowanie pracy programu pomimo awarii kluczowych operacji.

### 1. Wymagania

#### 1.1. Wymagania funkcjonalne

* Silne typowanie z obsługą typów prymitywnych (`int`, `float`, `bool`, `string`), złożonych (`File`, `Fileset`, `Directory`, `Error`) oraz wyliczeniowych, wspierane przez mechanizm lokalnej inferencji typów oraz rygorystyczną, dynamiczną weryfikację typów.
* Interakcja z użytkownikiem poprzez konsolę (`print` - wypisywanie na standardowe wyjście, `input` - odczyt ze standardowego wejścia).
* Bezpośrednie skanowanie struktury katalogów za pomocą dedykowanego konstruktora kolekcji (`Fileset`), tworzenie bezpiecznych "uchwytów" do pojedynczych bytów (`File`, `Directory`) oraz wykonywanie operacji dyskowych (kopiowanie, przenoszenie, usuwanie, zmiana nazw) poprzez wywoływanie metod na obiektach `File` i `Directory`.
* Dedykowane, bezpieczne operatory (np. złączenia i różnice zbiorów) oraz metody pozwalające na łańcuchowe filtrowanie, sortowanie i iterację po wynikach wyszukiwania z wykorzystaniem niejawnego kontekstu ewaluacji i symbolu referencji (`$`).
* Obsługa instrukcji warunkowych (`if/elif/else`), pętli warunkowych (`while`), bezpiecznych pętli iteracyjnych (`foreach`), instrukcji skoku (`break`, `continue`) oraz mechanizmu przechwytywania błędów czasu wykonania (`try/catch` z obsługą wielokrotnych bloków filtrujących typ błędu). Język wspiera również operatory przypisania złożonego (`+=`, `-=`, `*=`, `/=`).
* Możliwość deklarowania własnych funkcji (w tym obsługujących rekurencję) z możliwością dodania wartości domyślnych.

#### 1.2. Wymagania niefunkcjonalne

* Interpreter oraz wbudowane mechanizmy języka (np. obsługa ścieżek bezwzględnych) są projektowane natywnie dla systemów z rodziny Linux/POSIX.
* Interpreter zrealizowany w języku Python, oparty na potoku przetwarzania: StreamReader -> Lexer -> Parser -> Interpreter.
* Całkowita niemutowalność reprezentacji danych w pamięci (zmiennych i obiektów) w celu zapobiegania ukrytym efektom ubocznym wewnątrz logiki skryptu (np. niejawnej modyfikacji oryginalnego zbioru plików wewnątrz funkcji).
* Bezwzględne przerywanie skryptu w przypadku nieobsłużonych błędów (np. brak uprawnień do pliku).
* Optymalizacja zużycia pamięci poprzez przekazywanie typów złożonych przez referencję oraz realizację kolekcji w oparciu o słownik indeksowany absolutną ścieżką pliku, co gwarantuje unikalność elementów i deterministyczny, alfabetyczny porządek iteracji.
* Standaryzacja komunikatów o błędach za pomocą wbudowanego, niemutowalnego obiektu `Error` oraz globalnych literałów wyliczeniowych (np. `IOError`, `ValueError`). Każdy błąd musi informować użytkownika o dokładnej lokalizacji problemu (numer linii i kolumny), źródle awarii oraz jasno precyzować naturę usterki.
* Precyzyjne raportowanie błędów leksykalnych i składniowych z dokładnym wskazaniem ich lokalizacji w kodzie źródłowym (numer linii i kolumny). Wykrycie nieprawidłowości na etapie budowy drzewa natychmiastowo przerywa analizę.
* Dynamiczna weryfikacja semantyczna - wszelkie błędy takie jak odwołania do niezadeklarowanych zmiennych czy błędne wywołania funkcji są natychmiastowo wyłapywane w trakcie ewaluacji kodu przez interpreter, co skutkuje bezpiecznym przerwaniem działania skryptu.

---

### 2. Typy danych i zmienne

Język charakteryzuje się silnym typowaniem z dynamiczną weryfikacją w czasie wykonania. Dzięki lokalnej inferencji typów programista nie musi jawnie określać typu zmiennej podczas jej inicjalizacji, jednak raz ustalony typ jest rygorystycznie pilnowany przez interpreter podczas kolejnych przypisań i wykonywania operacji. W celu zapewnienia większej elastyczności i zwiększenia wygody użytkownika zdefiniowana została zamknięta lista dozwolonych, niejawnych konwersji.

#### 2.1. Wbudowane typy danych

Język operuje na 9 podstawowych typach danych:

1. **`int`** 
   * Reprezentuje 64-bitową liczbę całkowitą ze znakiem (zakres od `-9 223 372 036 854 775 808` do `9 223 372 036 854 775 807`). 
   * Próba przypisania wartości przekraczającej ten zakres lub wynik operacji arytmetycznej przekraczający ten zakres skutkuje zgłoszeniem błędu czasu wykonania (`ArithmeticError`) i przerwaniem wykonywania programu.

2. **`float`** 
   * Reprezentuje 64-bitową liczbę zmiennoprzecinkową
   * Literał liczbowy w kodzie może zawierać maksymalnie 15 cyfr znaczących. Przekroczenie tego limitu powoduje błąd leksykalny.
   * Wartości przekraczające dopuszczalny zakres zmiennoprzecinkowy w trakcie obliczeń generują błąd czasu wykonania (`ArithmeticError`).
   * **Rzutowanie niejawne:** Język dopuszcza bezpieczną promocję typu `int` na `float` w wyrażeniach arytmetycznych (np. dodanie `int + float` zwróci `float`).

3. **`bool`** 
   * Przyjmuje wyłącznie wartości `true` lub `false`.
   * **Rzutowanie niejawne:** Dla wygody programisty język dopuszcza niejawne rzutowanie wewnątrz warunków instrukcji `if`, `elif` oraz `while`, a także dla wszystkich operandów operatorów logicznych (`and`, `or`, `!`):
      * Typy liczbowe (`int`, `float`) - wartość `0` (lub `0.0`) ewaluuje do `false`, każda inna do `true`.
      * Typ `string` - pusty ciąg znaków `""` ewaluuje do `false`, każdy inny do `true`.
      * Typ `Fileset` - pusty zbiór (`.count == 0`) ewaluuje do `false`, zbiór posiadający minimum jeden element do `true`.
      * Typy `File` oraz `Directory` - ewaluują do `true` wyłącznie wtedy, gdy reprezentowany przez nie fizyczny plik lub katalog aktualnie istnieje na dysku (następuje niejawne wywołanie metody `.exists()`). Jeśli fizyczny byt nie istnieje, obiekt ewaluuje do `false`.

4. **`string`**
   * Ograniczony obustronnie cudzysłowem, np. `"text"`.
   * Może zawierać dowolne znaki. Wspiera znaki ucieczki: `\n`, `\t`, `\"` oraz `\\`. Wystąpienie niezamkniętego cudzysłowu do końca linii kodu generuje błąd leksykalny.

5. **`File`**
   * Reprezentuje pojedynczy fizyczny plik w systemie.   
   * **Wszystkie atrybuty obiektu `File` są właściwościami tylko do odczytu.** Fizyczna modyfikacja plików odbywa się wyłącznie poprzez wywoływanie na nich odpowiednich metod.
   * Obiekt `File` jest niemodyfikowalnym snapshotem metadanych pliku, pobranym dokładnie w momencie jego utworzenia. Wszystkie właściwości odzwierciedlają stan pliku z chwili utworzenia obiektu i nigdy nie są odświeżane. Metody operacyjne (`.rename()`, `.move_to()`, `.copy_to()`, `.delete()`) zwracają nowe obiekty `File` reprezentujące wynik operacji, natomiast oryginalny obiekt pozostaje niezmieniony.
   * **Właściwości:**
      * `.name` -> zwraca typ `string` (nazwa bazowa pliku, bez końcowego rozszerzenia). W przypadku plików ukrytych typu POSIX (np. `".bashrc"`), cała nazwa traktowana jest jako nazwa bazowa.
      * `.ext` -> zwraca typ `string` (rozszerzenie pliku wyodrębnione od ostatniej kropki, np. `".pdf"`).
        * *Przykłady:*
            * Plik `document.pdf`: `.name == "document"`, `.ext == ".pdf"`
            * Plik `Makefile`: `.name == "Makefile"`, `.ext == ""`
            * Plik `.bashrc`: `.name == ".bashrc"`, `.ext == ""`
            * Plik `archive.tar.gz`: `.name == "archive.tar"`, `.ext == ".gz"`
      * `.fullname` -> zwraca typ `string` (pełna nazwa pliku z rozszerzeniem, np. `"raport.pdf"`).
      * `.path` -> zwraca typ `string` (pełna, bezwzględna i znormalizowana ścieżka dostępu. W przypadku symlinków zachowana ścieżka również jest normalizowana, jednak ze względów bezpieczeństwa wskazuje ona na symlink, a nie na jego zawartość).
      * `.size` -> zwraca typ `int` (dokładny rozmiar zawartości pliku w bajtach). W przypadku obiektów reprezentujących pliki, które nie istnieją jeszcze fizycznie na dysku, zwraca `0`.
      * `.allocated_size` -> zwraca typ `int` (rzeczywisty rozmiar miejsca zajmowanego przez plik na dysku w bajtach, wynikający z alokacji bloków systemu plików). Dla nieistniejących plików zwraca `0`. 
      **Uwaga:** właściwość jest w pełni obsługiwana wyłącznie na systemach POSIX (Linux, macOS). Na platformach nieposiadających atrybutu `st_blocks` (np. Windows) interpreter zgłasza ostrzeżenie systemowe i zawsze zwraca `0`.

6. **`Directory`**
   * Reprezentuje pojedynczy fizyczny folder (katalog) w systemie.
   * **Wszystkie atrybuty obiektu `Directory` są właściwościami tylko do odczytu.** Fizyczna modyfikacja katalogów odbywa się wyłącznie poprzez wywoływanie na nich odpowiednich metod.
   * Obiekt `Directory` jest niemodyfikowalnym snapshotem metadanych katalogu, pobranym dokładnie w momencie jego utworzenia. Metody operacyjne (`.rename()`, `.move_to()`, `.copy_to()`, `.delete()`) zwracają nowe obiekty `Directory` reprezentujące wynik operacji, natomiast oryginalny obiekt pozostaje niezmieniony.
   * **Właściwości:**
      * `.name` -> zwraca typ `string` (nazwa katalogu, np. `"home"`).
      * `.path` -> zwraca typ `string` (pełna, bezwzględna ścieżka dostępu do katalogu, znormalizowana analogicznie jak w przypadku obiektu `File`).

7. **`Fileset`**
   * Reprezentuje kolekcję unikalnych obiektów typu `File` oraz `Directory`. 
   * Nie posiada indeksów numerycznych. Unikalność elementów jest gwarantowana przez ich ścieżkę (`.path`). Domyślnie elementy są iterowane w stałym, deterministycznym porządku alfabetycznym (rosnąco) według ścieżki. Porządek iteracji może jednak zostać zmieniony w wyniku użycia wbudowanych metod sortujących (np. `.order_descending()`), które zwracają nową instancję zbioru z zachowaniem ustalonej kolejności.
   * Zbiór nie dopuszcza duplikatów. Interpreter ocenia tożsamość obiektów wyłącznie na podstawie ich właściwości `.path`. 
   * **Właściwości:**
      * `.count` -> zwraca typ `int` (aktualna ilość wszystkich elementów w zbiorze).
      * `.size` -> zwraca typ `int` (suma rozmiarów wszystkich obiektów typu `File` w zbiorze, wyrażona w bajtach).
      * `.allocated_size` -> zwraca typ `int` (suma rzeczywistego rozmiaru miejsca zajmowanego na dysku przez wszystkie obiekty typu `File` w zbiorze, wyrażona w bajtach). Analogicznie jak w przypadku `File` właściwość jest w pełni obsługiwana wyłącznie na systemach POSIX.

8. **`Error`**
   * Reprezentuje obiekt błędu czasu wykonania, generowany przez interpreter i przechwytywany wyłącznie w bloku `catch`.
   * **Właściwości:**
      * `.code` -> zwraca wartość wyliczeniową typu `Error` jednoznacznie definiującą rodzaj błędu. Dostępne wartości: `Error.ValueError`, `Error.PermissionError`, `Error.IOError`, `Error.LimitExceeded`, `Error.ArithmeticError`, `Error.UnknownError`. Wartości te są też dostępne bezpośrednio przez nazwę (np. `ValueError`), mogą być rzutowane na typ `int` w celu uzyskania numerycznego kodu błędu (kody są zdefiniowane w rodziale 7.4).
      * `.msg` -> zwraca typ `string` (szczegółowy i czytelny dla człowieka komunikat błędu).
      * `.source` -> zwraca typ `string` (informacja o źródle błędu, np. numer linii w kodzie: `"Line 42"`).

9. **Typy Wyliczeniowe**
   * Język pozwala na definiowanie własnych, nazwanych typów wyliczeniowych za pomocą składni klamrowej poprzedzonej słowem kluczowym `enum`. Typy te mogą być deklarowane **wyłącznie globalnie**.
   * Literałom wyliczeniowym automatycznie i niejawnie przypisywane są kolejne liczby całkowite (indeksowane od `0`). Programista może jednak **jawnie nadpisać wartość liczbową** dla wybranego literału za pomocą operatora przypisania. Kolejne literały będą kontynuować inkrementację od ostatniej podanej wartości.
   
   *Przykład:*
     ```
     enum Status {
         START,       # domyślnie 0
         PENDING,     # domyślnie 1
         ERROR = 404, # nadpisane na 404
         FATAL        # kontynuuje od 404, więc wynosi 405
     }
     ```
    * Typy wyliczeniowe podlegają ścisłym regułom unikalności, a ich naruszenie wyłapywane jest przez Parser już na etapie budowy drzewa obiektów i generuje błąd składniowy:
        * **Unikalność kluczy:** Wewnątrz jednego typu wyliczeniowego nazwy składowych nie mogą się powtarzać (np. `enum Color { RED, RED }` jest zabronione).
        * **Unikalność wartości:** Przypisane wartości liczbowe nie mogą się dublować.
    
    *Przykład:*
    ```
    enum Color { 
        RED,         # domyślnie 0
        GREEN,       # domyślnie 1
        BLUE = 0     # BŁĄD SKŁADNIOWY: Wartość 0 jest już przypisana do RED
    }
    ```
   * Dostęp do poszczególnych wartości odbywa się poprzez notację kropkową wywoływaną na nazwie typu: `Status.START`.
   * Wartości wyliczeniowe można porównywać operatorami równości (`==`, `!=`), rzutować na tekst operatorem `as string` (zwraca dokładną nazwę literału, np. `"ERROR"`) oraz rzutować na liczbę operatorem `as int` (zwraca przypisaną do literału wartość liczbową).

#### 2.2. Deklaracja, inicjalizacja, ponowne przypisanie i mutowalność

* Programista nie podaje jawnie typu zmiennej podczas jej deklaracji (z jedynym wyjątkiem parametrów w definicjach funkcji). We wszystkich innych przypadkach typ jest automatycznie dedukowany przez interpreter na podstawie wartości przypisanej po prawej stronie znaku równości (bądź niejawnie narzucany, jak w przypadku zmiennej w bloku `catch`).
    * *Przykład:* `x = 5;`              (Interpreter ustala, że `x` to `int`)
    * *Przykład:* `text = "hello";`     (Interpreter ustala, że `text` to `string`)
* Język nie dopuszcza deklaracji zmiennej bez jej natychmiastowej inicjalizacji.
* Mimo braku słów kluczowych typów przy zmiennych, język pozostaje silnie typowany. Typ zmiennej zostaje "zamrożony" w pamięci interpretera w momencie jej pierwszej inicjalizacji. Próba przypisania do niej później wartości o innym typie zostanie zablokowana i wygeneruje błąd semantyczny, który natychmiastowo przerwie działanie skryptu.
    * *Przykład:* 
        ```
        counter = 0;                    # Utworzenie zmiennej typu int
        counter += 1;                   # Poprawne
        counter = "one";                # Błąd semantyczny - niezgodność typów (oczekiwano int, podano string)
        ```
* Należy pamiętać, że wszystkie obiekty w języku (zarówno typy proste, jak i złożone oraz wyliczeniowe) są **niemutowalne**:
    * **Typy proste:** Operacja przypisania nowej wartości polega na wygenerowaniu w pamięci zupełnie nowego obiektu i przepięciu do niego referencji zmiennej.
    * **Typy złożone i wyliczeniowe:** Atrybuty obiektów `File`, `Directory` oraz `Error` są właściwościami wyłącznie do odczytu. Wartości wyliczeniowe po zainicjowaniu nie mogą być modyfikowane. Operacje na zbiorach `Fileset` co do zasady generują i zwracają **zupełnie nowy obiekt zbioru**, pozostawiając oryginalną kolekcję nienaruszoną w pamięci. **Wyjątkiem** jest sytuacja, w której na obiekcie `Fileset` została wykonana operacja `+` lub `-`, w wyniku której stan kolekcji nie ulega zmianie. Wówczas interpreter zwraca referencję do istniejącego, niemutowalnego obiektu `Fileset`. Dla `+` jest to lewy operand, gdy prawy jest już jego podzbiorem, lub prawy operand, gdy lewy jest już podzbiorem prawego; dla `-` jest to lewy operand, gdy żaden z odejmowanych elementów nie należy do zbioru.

#### 2.3. Zasięg widoczności i przykrywanie zmiennych

* Język nie posiada globalnego zasięgu dla zmiennych.
* Czas życia i widoczność zmiennej są ograniczone do bloku kodu, w którym została zadeklarowana. Blok kodu wyznaczają nawiasy klamrowe `{ }`. Zmienna zadeklarowana w danym bloku jest widoczna we wszystkich jego blokach wewnętrznych. 
    * *Przykład:*
        ```
        x = 5;
        {
            y = x - 2;                  # Poprawne (x jest widoczne w bloku wewnętrznym)
        }
        print(y);                       # BŁĄD SEMANTYCZNY - odwołanie do niezadeklarowanej zmiennej y (poza jej blokiem życia)
        ```
* Ze względu na brak słów kluczowych określających deklarację, język **nie obsługuje przykrywania zmiennych**. Użycie w bloku wewnętrznym identyfikatora, który istnieje już w bloku zewnętrznym, zawsze skutkuje przypisaniem nowej wartości do istniejącej zmiennej zewnętrznej, a nie utworzeniem nowej, lokalnej zmiennej.
    * *Przykład:*
        ```
        a = 10;
        if (a == 10) {
            a = 20;                     # Nadpisanie zewnętrznej zmiennej 'a', a nie deklaracja nowej
            print(a);                   # Wypisane zostanie 20
        }
        print(a);                       # Wypisane zostanie 20, ponieważ zmienna zewnętrzna została zmodyfikowana
        ```

#### 2.4. Komentarze

Język obsługuje komentarze jednolinijkowe rozpoczynające się od znaku `#`. Analizator leksykalny wczytuje wszystkie znaki znajdujące się po symbolu `#` aż do napotkania znaku nowej linii i przekształca je w token. Następnie analizator składniowy celowo ignoruje te tokeny podczas budowy drzewa obiektów, dzięki czemu nie mają one żadnego wpływu na ewaluację i wykonanie skryptu.

#### 2.5. Identyfikatory i zasady nazewnictwa

Nazwy zmiennych, typów oraz funkcji podlegają rygorystycznym regułom. Naruszenie tych zasad jest wyłapywane na różnych etapach przetwarzania kodu, w zależności od natury błędu:

* Identyfikator może składać się wyłącznie z małych i wielkich liter alfabetu angielskiego (`a-z`, `A-Z`), cyfr (`0-9`) oraz znaku podkreślenia (`_`). Użycie niedozwolonego znaku (np. `@`, `&`) skutkuje **błędem leksykalnym**.
* Identyfikator musi zaczynać się od litery. Rozpoczynanie nazwy od cyfry lub znaku podkreślenia jest zabronione i generuje błąd (leksykalny dla znaku `_`, składniowy dla cyfry).
* Maksymalna długość identyfikatora wynosi **255 znaków**. Przekroczenie tego limitu jest wykrywane na etapie budowy tokenów i generuje **błąd leksykalny**.
* Język jest w pełni wrażliwy na wielkość liter. Zmienne `variable`, `Variable` oraz `VARIABLE` są traktowane przez interpreter jako trzy zupełnie niezależne identyfikatory.
* Identyfikator nie może być zarezerwowanym słowem kluczowym (`if`, `elif`, `else`, `while`, `foreach`, `in`, `break`, `continue`, `return`, `and`, `or`, `as`, `is`, `enum`, `try`, `catch`). Próba ich użycia jako nazwy zmiennej wygeneruje **błąd składniowy**.
* Nazwy wbudowanych typów danych (`int`, `float`, `bool`, `string`, `File`, `Directory`, `Fileset`, `Error`), wbudowanych literałów błędów (np. `ValueError`, `IOError`), wbudowanych stałych logicznych (`true`, `false`) oraz funkcji wbudowanych (`print`, `input`) leksykalnie są traktowane jako zwykłe identyfikatory. Dzięki temu kod taki jak `int = 10;`, `true = false;` czy `print = 12;` pomyślnie przechodzi etap parsowania i budowy drzewa. Jednak próba ich nadpisania, modyfikacji lub redefinicji zostanie zablokowana na etapie wykonania przez interpreter i wygeneruje **błąd semantyczny**.
* Z powyższych reguł wyłączony jest pojedynczy znak dolara (`$`). Jest to specjalny, wbudowany identyfikator referencyjny, pełniący rolę zmiennej lokalnej wyłącznie wewnątrz niejawnego kontekstu metod strumieniowych obiektu `Fileset` (np. `.where()` czy `.each()`). Próba przypisania do niego wartości (np. `$ = 5;`) lub użycia jako nazwy własnej funkcji skończy się **błędem semantycznym**.
* Przestrzeń nazw dla **funkcji** oraz **typów wyliczeniowych** tworzonych przez programistę jest wspólna i chroniona. Próba zdefiniowania dwóch funkcji o tej samej nazwie, dwóch typów wyliczeniowych o tej samej nazwie, lub typu wyliczeniowego o nazwie istniejącej funkcji (i odwrotnie) zostanie zablokowana przez Parser na etapie budowania drzewa obiektów i wygeneruje **błąd składniowy**.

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
| `dowolny typ` | `is` | `Typ` (nazwa) | `bool` | Sprawdzenie typu w czasie wykonania. Zwraca `true`, jeśli lewy operand jest instancją typu podanego po prawej stronie (np. `element is File`). |
| `int`, `float`, `string`, `File`, `Directory`, `Fileset` | `and`, `or` | `int`, `float`, `string`, `File`, `Directory`, `Fileset` | `bool` | Koniunkcja (AND) i alternatywa (OR) logiczna. Interpreter niejawnie rzutuje operandy na typ `bool` przed dokonaniem ewaluacji. Typy wyliczeniowe i `Error` nie podlegają niejawnemu rzutowaniu na `bool`, w związku z czym użycie ich jako operandów generuje błąd semantyczny. Operator `and` nie ewaluuje prawego operandu, jeżeli lewy jest `false`, analogicznie `or` nie ewaluuje prawego operandu, jeżeli lewy jest `true`. |
| `string` | `+` | `string` | `string` | Konkatenacja dwóch ciągów znaków. |
| `string` | `==`, `!=` | `string` | `bool` | Sprawdzenie identyczności dwóch ciągów znaków. |
| `Typ wyliczeniowy` | `==`, `!=` | `Typ wyliczeniowy` | `bool` | Sprawdzenie tożsamości. Wymaga, aby oba operandy należały do **tego samego** typu wyliczeniowego (np. oba to `Status`). Zwraca `true` dla `==`, jeśli reprezentują ten sam literał. Próba porównania wartości z dwóch różnych typów wyliczeniowych (np. `Status.OK == OtherStatus.OK`) generuje błąd semantyczny. |
| `Error` | `==`, `!=` | `Wbudowany literał błędu` | `bool` | Operacja wprowadzona w celu uproszczenia sprawdzania typów błędów wewnątrz warunku `catch`. Interpreter niejawnie sprawdza właściwość `.code` obiektu błędu. Zwraca `true` dla `==`, jeśli kody są identyczne. Próba przyrównania obiektu `Error` do jakiegokolwiek innego typu, w tym do typu wyliczeniowego zdefiniowanego przez programistę, zostanie zablokowana przez interpreter i wygeneruje błąd semantyczny. |
| `File` | `==`, `!=` | `File` | `bool` | Sprawdzenie tożsamości dwóch plików. Zwraca `true` dla `==` wyłącznie wtedy, gdy ich pełne ścieżki (`.path`) są identyczne. |
| `Directory` | `==`, `!=` | `Directory` | `bool` | Sprawdzenie tożsamości dwóch katalogów. Zwraca `true` dla `==` wyłącznie wtedy, gdy ich pełne ścieżki (`.path`) są identyczne. |
| `Fileset` | `==`, `!=` | `Fileset` | `bool` | Sprawdzenie identyczności dwóch zbiorów. Zwraca `true` dla `==` jeśli oba zbiory zawierają dokładnie te same obiekty, niezależnie od ich kolejności. |
| `Fileset` | `+` | `Fileset` | `Fileset` | Suma zbiorów. Zwraca **nowy** obiekt `Fileset` zawierający unikalne obiekty z obu kolekcji. Jeśli prawy zbiór w całości zawiera się w lewym (lub jest pusty), zwraca referencję do **lewego** zbioru. Jeśli lewy zbiór w całości zawiera się w prawym (lub jest pusty), zwraca referencję do **prawego** zbioru. |
| `Fileset` | `-` | `Fileset` | `Fileset` | Różnica zbiorów. Zwraca **nowy** obiekt `Fileset` z elementami lewego zbioru, których nie ma w prawym. Jeśli żaden element nie został usunięty, zwraca referencję do **lewego** zbioru. |
| `Fileset` | `+` | `File` lub `Directory` | `Fileset` | Dodaje pojedynczy obiekt do zbioru. Zwraca **nowy** obiekt `Fileset`. Jeśli obiekt już istnieje w zbiorze, operacja zwraca referencję do **oryginalnego** zbioru. |
| `File` lub `Directory` | `+` | `Fileset` | `Fileset` | Dodaje pojedynczy obiekt do zbioru (przemienność operatora `+`). Działa analogicznie jak `Fileset + File` (zwraca nowy zbiór lub referencję do prawego zbioru). |
| `Fileset` | `-` | `File` lub `Directory` | `Fileset` | Usuwa wskazany obiekt ze zbioru. Zwraca **nowy** obiekt `Fileset`. Jeśli obiektu nie było w zbiorze, operacja zwraca referencję do **oryginalnego** zbioru. |

**Uwaga:** Operatory takie jak `+=`, `-=`, `*=` oraz `/=` podlegają dokładnie tym samym regułom zgodności typów, co ich podstawowe odpowiedniki (`+`, `-`, `*`, `/`) przedstawione w powyższej tabeli. Wszelkie próby użycia przypisania złożonego dla niezgodnych typów (np. `file += 5`) zostaną zablokowane na etapie wykonania przez interpreter i wygenerują błąd semantyczny.

#### 3.2. Operatory jednoargumentowe

* `!` (Negacja logiczna): Dostępna dla typów wspierających ewaluację logiczną (`bool`, `int`, `float`, `string`, `Fileset`, `File` oraz `Directory`). Interpreter najpierw niejawnie rzutuje argument na typ `bool`, a następnie odwraca jego stan. 
  * *Przykłady:* `!""` zwróci `true`, pusty zbiór `!Fileset("/empty_dir")` zwróci `true`, a nieistniejący plik `!my_file` zwróci `true`.
  * Próba użycia negacji na typach, które nie mają logicznej reprezentacji (Typy wyliczeniowe oraz `Error`), zostanie natychmiast zablokowana na etapie wykonania przez interpreter i wygeneruje błąd semantyczny.
  
#### 3.3. Hierarchia i priorytety operatorów

Kolejność wykonywania operacji w przypadku braku nawiasów grupujących jest ściśle zdefiniowana przez poniższą tabelę priorytetów. Poziom 1 oznacza najwyższy priorytet (operacje wykonywane w pierwszej kolejności). Kolumna "Łączność" definiuje kierunek ewaluacji w przypadku wystąpienia kilku operatorów o tym samym priorytecie obok siebie.

| Priorytet | Operator(y) | Opis | Łączność |
| :---: | :--- | :--- | :--- |
| **1** | `( )`, `.` | Nawiasy grupujące, wywołanie funkcji/metody, dostęp do właściwości obiektu | Lewostronna |
| **2** | `as` | Operator rzutowania typu | Lewostronna |
| **3** | `-`, `!` | Operatory jednoargumentowe | Niełączne |
| **4** | `*`, `/` | Mnożenie i dzielenie | Lewostronna |
| **5** | `+`, `-` | Dodawanie, odejmowanie, konkatenacja stringów, operacje na zbiorach | Lewostronna |
| **6** | `<`, `<=`, `>`, `>=`, `is` | Operatory relacyjne i sprawdzanie typu | Niełączne |
| **7** | `==`, `!=` | Operatory porównania | Niełączne |
| **8** | `and` | Koniunkcja logiczna | Lewostronna |
| **9** | `or` | Alternatywa logiczna | Lewostronna |
| **10** | `=`, `+=`, `-=`, `*=`, `/=` | Przypisanie i przypisanie złożone | Niełączne |

*Przykłady:*
* **Łączność lewostronna:** Operacje są grupowane od lewej do prawej. 
  Dla wyrażenia `10 - 4 - 2`, interpreter zewaluuje je jako `(10 - 4) - 2`, co da wynik `4`. 

* **Brak łączności (Niełączne):** Oznacza, że danego operatora nie można użyć kaskadowo w tym samym wyrażeniu bez oddzielenia go innymi operatorami lub bez jawnego użycia nawiasów. Próba kaskadowego zapisu zostanie odrzucona przez Parser i wygeneruje **błąd składniowy**.
  * *Błędy kaskadowania (błąd składniowy):* `a < b < c`, podwójna negacja `!!true` oraz wielokrotne przypisanie `a = b = 5;`
  * *Prawidłowe użycie:* `a < b and b < c`, oraz wyodrębnienie przypisań `b = 5; a = b;`
  * *Użycie nawiasów:* Zapis z nawiasami, np. `!(!true)` lub `(a < b) < c`, "resetuje" reguły parsera i pomyślnie przejdzie etap budowy drzewa obiektów. Należy jednak pamiętać o restrykcyjnym systemie typów - o ile `!(!true)` ostatecznie wykona się poprawnie, o tyle wyrażenie `(a < b) < c` wygeneruje w czasie działania błąd semantyczny (wynik w nawiasie ewaluuje do typu `bool`, a język nie pozwala na użycie operatora `<` dla wartości logicznych).

* **Przypisanie złożone:** Operatory takie jak `+=` czy `-=` stanowią skrócony zapis operacji na tej samej zmiennej (np. instrukcja `x += 5` jest wewnętrznie rozwijana przez interpreter do postaci `x = x + 5`).

#### 3.4. Rzutowanie jawne

Język udostępnia operator `as` dokonujący jawnej konwersji typów (`expression as type`).

* `as string` - konwertuje dowolny typ na reprezentację tekstową (`string`).
    * `int`, `float`, `bool` - standardowa reprezentacja liczbowa/logiczna.
    * Wartości wyliczeniowe - dokładna nazwa literału (np. `"CRITICAL"`).
    * `File`, `Directory`, `Fileset` `Error` - reprezentacja tekstowa obiektu (opisana w rozdziale `5.1.`) 
* `as int` - konwertuje:
    * `float` na `int` (odcięcie części ułamkowej, bez zaokrąglania).
    * `string` na `int` (jeśli ciąg znaków zawiera poprawną liczbę całkowitą, np. "312". Jeśli podano nieliczbowy ciąg znaków, interpreter przerwie działanie i zgłosi błąd czasu wykonania `ValueError`).
    * wartości wyliczeniowe na ich wewnętrzną reprezentację liczbową (np. `IOError as int` zwróci `3`).
* `as float` - konwertuje:
    * `string` na `float` (jeśli ciąg znaków reprezentuje poprawną liczbę, np. `"3.14"`. W przeciwnym razie interpreter zgłasza błąd czasu wykonania `ValueError`).
    * `int` na `float` (dodaje część ułamkową `.0`).
* `as bool` - konwertuje:
    * `int` oraz `float` na `bool` (wartości `0` i `0.0` ewaluują do `false`, każda inna wartość do `true`).
    * `string` na `bool` (pusty ciąg znaków `""` to `false`, każdy inny tekst to `true`).
    * `Fileset` na `bool` (pusty zbiór, czyli `.count == 0`, to `false`, minimum jeden element to `true`).
    * `File` oraz `Directory` na `bool` (zwraca `true` wyłącznie wtedy, gdy fizyczny plik/katalog istnieje na dysku).

Ponadto obsługiwane jest również rzutowanie tożsamościowe, np. `3.14 as float`, `"text" as string`, czy `file as File`

**Uwaga:** Próba rzutowania typów w sposób nieopisany powyżej (np. `File as int`, `Directory as float`, `Fileset as int`) jest nieobsługiwana. Zostanie to zablokowane na etapie wykonania przez interpreter i wygeneruje **błąd semantyczny**.

---

### 4. Funkcje

Język pozwala na definiowanie własnych podprogramów w postaci funkcji. Każda funkcja musi jawnie określać typy przyjmowanych argumentów oraz ewentualny typ zwracanej wartości (jeśli funkcja nie zwraca wartości, deklaracja typu zwrotnego jest pomijana).
Wszystkie funkcje muszą być deklarowane na globalnym poziomie skryptu. Język nie wspiera funkcji zagnieżdżonych (definiowania funkcji wewnątrz innej funkcji). Próba takiej deklaracji zostanie natychmiast odrzucona przez Parser jako **błąd składniowy**.

#### 4.1. Deklaracja i wywoływanie

Definicja funkcji rozpoczyna się bezpośrednio od unikalnej nazwy, po której następuje lista parametrów w nawiasach okrągłych. Jeśli funkcja zwraca wartość, typ zwracany podawany jest za nawiasami. Ciało funkcji znajduje się w nawiasach klamrowych. 
Funkcja deklarująca zwracany typ musi w trakcie swojego działania wykonać instrukcję `return` zwracającą wartość ściśle zgodną z deklaracją. Próba zwrócenia wartości o niezgodnym typie lub zakończenie działania takowej funkcji bez wywołania `return` zostanie wychwycona przez interpreter i wygeneruje **błąd semantyczny**.

* *Przykład:*
    ```
    sum(int a, int b) int {
        result = a + b;
        return result;
    }
    
    # Wywołanie wewnątrz innego bloku kodu
    calculations = sum(5, 10);
    ```

W przypadku, gdy funkcja nie zwraca żadnej wartości (odpowiednik typu `void` z innych języków programowania), programista pomija deklarację typu przed nawiasem klamrowym. Instrukcja zwrotu na końcu takiego bloku nie jest wymagana. Można jednak w dowolnym miejscu użyć pustej instrukcji `return;`, aby natychmiastowo przerwać wykonywanie funkcji (próba zwrócenia jakiejkolwiek wartości w takim wypadku wygeneruje **błąd semantyczny**).

* *Przykład:*
    ```
    print_file_info(File file) {
        if (file.size == 0) {
            print("Plik jest pusty.");
            return; 
        }
        
        print("Nazwa pliku: ", file.fullname);
        print("Rozmiar logiczny: ", file.size, " bajtów");
        print("Rozmiar na dysku: ", file.allocated_size, " bajtów");
    }
    ```

#### 4.2. Przekazywanie argumentów

Podczas każdego wywołania podprogramu, interpreter ściśle weryfikuje zgodność przekazanych argumentów z sygnaturą funkcji. Próba przekazania niewłaściwej liczby argumentów (np. mniej niż wynosi liczba parametrów wymaganych, lub więcej niż wynosi łączna liczba parametrów) albo argumentów o niezgodnych typach, natychmiastowo przerwie działanie programu i wygeneruje **błąd semantyczny**. 

Wszystkie typy danych w języku Loon (zarówno proste, jak i złożone) są całkowicie niemutowalne. Dzięki temu interpreter optymalizuje zarządzanie pamięcią, przekazując wszystkie argumenty do funkcji **przez referencję**. Takie podejście zapobiega zbędnemu kopiowaniu struktur (np. zbiorów `Fileset`) przy jednoczesnej gwarancji braku efektów ubocznych. Każda operacja "modyfikująca" argument (np. dodanie pliku do zbioru) tworzy w pamięci zupełnie nowy obiekt, pozostawiając oryginalne dane w nienaruszonym stanie.

#### 4.3. Rekurencja

Język wspiera rekurencję, pozwalając funkcji na wywoływanie samej siebie wewnątrz własnego bloku kodu. Aby jednak zabezpieczyć środowisko przed zawieszeniem się w nieskończonej pętli lub przepełnieniem stosu wywołań, interpreter posiada wbudowany limit maksymalnej głębokości rekurencji (domyślnie 1000 zagnieżdżonych wywołań). Próba przekroczenia tego limitu skutkuje natychmiastowym przerwaniem działania skryptu i zgłoszeniem błędu czasu wykonania (`LimitExceeded`).

#### 4.4. Przeciążanie i parametry domyślne

Język **nie** wspiera przeciążania funkcji. W danym skrypcie nazwa funkcji musi być unikalna. Parser potraktuje próbę stworzenia dwóch funkcji o tej samej nazwie jako **błąd składniowy**.

Aby zapewnić elastyczność, język obsługuje **parametry opcjonalne z wartościami domyślnymi**.
* Parametry opcjonalne muszą znajdować się na samym końcu listy argumentów w definicji funkcji, w przeciwnym wypadku interpreter wygeneruje **błąd semantyczny**.
* Jeśli podczas wywołania funkcji programista pominie argumenty opcjonalne (podając ich mniej, niż wynosi pełna sygnatura funkcji), interpreter automatycznie podstawi ich domyślne wartości. Argumenty dopasowywane są wyłącznie pozycyjnie (od lewej do prawej).

* *Przykład:*
    ```
    scan_configs(string path, bool include_hidden = false, int max_depth = 1) Fileset {
        # Ciało funkcji
    }
    
    # Poprawne wywołania tej samej funkcji:
    f1 = scan_configs("/etc/app");
    # include_hidden = false, max_depth = 1
    
    f2 = scan_configs("/home/user", true);
    # include_hidden = true,  max_depth = 1
    
    f3 = scan_configs("/var/log", true, 5);
    # include_hidden = true, max_depth = 5
    
    f4 = scan_configs("/home/user", 3);
    # Błąd semantyczny - niezgodność typów (oczekiwano bool)
    ```

---

### 5. Biblioteka standardowa i operacje systemowe

Język dostarcza zestaw wbudowanych funkcji zaimplementowanych bezpośrednio w interpreterze. Interakcja z systemem plików opiera się na tworzeniu obiektów i wywoływaniu na nich metod. Próba wywołania metod dyskowych z niepoprawną ścieżką lub brakiem uprawnień systemu operacyjnego skutkuje przerwaniem bieżącej operacji i wygenerowaniem obiektu błędu czasu wykonania (np. z kodem `IOError` lub `PermissionError`). Błąd ten może zostać bezpiecznie przechwycony przez programistę w bloku `catch`, a w przypadku braku obsługi doprowadzi do natychmiastowego przerwania działania całego skryptu.

#### 5.1. Operacje wejścia/wyjścia

* `print(arg1, arg2, ...)`
    * Funkcja przyjmuje dowolną liczbę argumentów dowolnego typu. 
    * Interpreter niejawnie rzutuje każdy z przekazanych argumentów na typ tekstowy (odpowiednik użycia operatora `as string`), a następnie łączy je ze sobą bezpośrednio w jeden ciąg znaków. Na samym końcu wypisuje wynik na standardowe wyjście, dodając znak nowej linii.
    * *Przykład:* `print("Rozmiar pliku ", file.name, " to ", file.size, " bajtów.");`
* `input(arg1, arg2, ...) string`
    * Działa analogicznie do funkcji `print` w kwestii przyjmowania argumentów: przyjmuje dowolną liczbę parametrów, rzutuje je na tekst i łączy bezpośrednio ze sobą, aby wyświetlić prompt dla użytkownika, a następnie zatrzymuje wykonywanie skryptu i oczekuje na wprowadzenie tekstu ze standardowego wejścia (aż do wciśnięcia klawisza Enter). 
    * Funkcja zawsze zwraca wprowadzony przez użytkownika ciąg znaków jako `string`. Aby wczytać liczbę, należy użyć jawnego rzutowania.
    * *Przykład:* `limit = input("Podaj limit plików dla folderu ", folder.name, ": ") as int;`
* **Reprezentacja obiektów:**
    * W przypadku przekazania do funkcji `print` lub `input` całego obiektu typu złożonego lub wyliczeniowego, mechanizm niejawnego rzutowania generuje jego ustandaryzowaną reprezentację tekstową:
        * Typy `File` oraz `Directory` rzutowane są do formatu ze znacznikiem typu i pełną ścieżką, np. `<File: /home/user/dokument.txt>`.
        * Typ `Fileset` rzutowany jest do formatu zawierającego informację o liczbie elementów oraz bezpieczny podgląd zawartości (maksymalnie 3 pierwsze elementy pobrane ze zbioru, zgodnie z jego aktualnym porządkiem sortowania). Zapobiega to zalaniu konsoli przy ogromnych kolekcjach, dając jednocześnie podgląd faktycznego stanu kolekcji.
          * *Przykłady:*
            * Zbiór domyślny (alfabetyczny): `<Fileset [15 elements]: "/app/a.log", "/app/b.log", "/app/c.log", ...>`
            * Zbiór po użyciu `.order_descending()`: `<Fileset [15 elements]: "/app/huge_video.mp4", "/app/database.tar.gz", "/app/archive.zip", ...>`
            * Pusty zbiór: `<Fileset [empty]>`
        * Typ `Error` rzutowany jest do formatu zawierającego kod oraz wiadomość, np: `<Error [IOError]: Access denied>` lub `<Error [PermissionError]: Permission denied>`.
        * Wartości wyliczeniowe rzutowane są bezpośrednio na swoją dokładną nazwę tekstową (np. `"IOError"` lub `"CRITICAL"`).

#### 5.2. Konstruktory typów złożonych

* `File(string path)`
    * Zwraca obiekt `File` będący wirtualnym "uchwytem" dla wskazanej ścieżki. Obiekt zostaje utworzony niezależnie od tego, czy fizyczny plik aktualnie istnieje na dysku, dla nieistniejących plików właściwości odczytujące rozmiar zwracają wartość `0`.  
* `Directory(string path)`
    * Zwraca obiekt `Directory` będący wirtualnym "uchwytem" dla wskazanej ścieżki. Podobnie jak w przypadku pliku, fizyczny katalog nie musi istnieć w momencie tworzenia obiektu.
* `Fileset(string path, int max_depth = 0)`
    * Zwraca zbiór (`Fileset`) zawierający pliki (`File`) oraz podkatalogi (`Directory`) znalezione pod podaną ścieżką `path`.
    * Jeśli podana ścieżka `path` nie istnieje fizycznie na dysku lub nie jest katalogiem, konstruktor bezpiecznie zwróci pusty zbiór.
    * Parametr opcjonalny `max_depth` określa maksymalną głębokość przeszukiwania:
        * `0` (domyślnie): skanuje wyłącznie bezpośrednich potomków podanej ścieżki, bez wchodzenia w ich podkatalogi.
        * `> 0`: określa ile poziomów podkatalogów funkcja ma przeszukać (np. `1` oznacza wejście tylko jeden poziom w dół).
        * `-1`: używany w celu pełnego, rekurencyjnego przeskanowania katalogu. 
        * Próba przekazania wartości mniejszej niż `-1` zostanie zablokowana przez interpreter i wygeneruje błąd czasu wykonania `ValueError`.
        * Symlinki są dodawane do zbioru jako niezależne elementu typu `File` lub `Directory` w zależności od tego na co wskazują. Sama zawartość nie jest rekurencyjnie skanowana, co zapobiega nieskończonej pętli w przypadku symlinków cyklicznych. Ponieważ ścieżka symlinku i ścieżka jego celu są z definicji różne, jeżeli cel symlinku sam w sobie zostałby zeskanowany jako element zbioru, oba elementy pojawią się w zbiorze niezależnie. Wywołanie metody dyskowej (np. `.delete()`) na elemencie będącym symlinkiem operuje wyłącznie na samym dowiązaniu, nie modyfikując jego celu.

#### 5.3. Metody obiektu Fileset

Metody `Fileset` nigdy nie modyfikują oryginalnego zbioru w pamięci. Metody filtrujące, sortujące i selekcji zwracają nowy obiekt `Fileset` (z wyjątkiem metody `.each()`, która nie zwraca żadnej wartości). Niektóre z poniższych metod przyjmują jako argument `dollar_expression`, które jest rozumiane jako wyrażenie z użyciem specjalnego symbolu `$` stanowiącego referencję do aktualnie przetwarzanego obiektu. Symbol ten pozwala na wykonanie funkcji na obiekcie, np. `print($)`, odwołanie się do jego właściwości, np. `$.size`, `$.name` czy `$.ext`, a także na wykonanie metody operacyjnej z udziałem przetwarzanego obiektu, np. `$.move_to("/dir")`. Metody przyjmujące `dollar_expression` jako argument wykonują podane przez użytkownika wyrażenie iteracyjnie na każdym kolejnym elemencie oraz na podstawie uzyskanych rezultatów dokonują filtrowania/sortowania.
Użycie wyrażenia niezawierającego symbolu `$` jest również semantycznie poprawne, jednak zostanie ono zewaluowane do tej samej wartości dla każdego elementu, co w praktyce jest rzadko przydatne.

**Metody filtrujące:**
* `.filter_dirs()` -> Zwraca zbiór zawierający wyłącznie obiekty typu `Directory`.
* `.filter_files()` -> Zwraca zbiór zawierający wyłącznie obiekty typu `File`.
* `.where(dollar_expression)` -> Zwraca zbiór obiektów spełniających podany warunek logiczny. Jeżeli podane `dollar_expression` nie może zostać zrzutowane na typ `bool`, generowany jest **błąd semantyczny**. 
  * *Przykład:* `movies = movies.filter_files().where($.size > 50000);`
  * *Przykład:* `pdfs = documents.where($.ext == ".pdf");`
  * *Błąd:* `documents = documents.where(Status.OK);` 

**Metody sortujące:**
* `.order_ascending(dollar_expression)` -> Zwraca zbiór uporządkowany rosnąco według wyniku ewaluacji wyrażenia. Wyrażenie to musi ewaluować do typu `int`, `float` lub `string`. Próba sortowania po typie logicznym (np. `.order_ascending($.size > 10)`) lub typach złożonych zostanie zablokowana przez interpreter i wygeneruje **błąd semantyczny**.
  * *Przykład:* `ascending = movies.order_ascending($.size);`
* `.order_descending(dollar_expression)` -> Zwraca zbiór uporządkowany malejąco. Analogicznie obowiązują te same reguły zgodności typów wyrażenia, co w przypadku metody `order_ascending`.
  * *Przykład:* `descending = movies.order_descending($.size);`

**Metody selekcji i iteracji:**
* `.first()` -> Zwraca pojedynczy obiekt (`File` lub `Directory`), który znajduje się na pierwszej pozycji. Jeśli zbiór jest pusty, interpreter generuje błąd czasu wykonania `ValueError`.
  * *Przykład:* `biggest = movies.order_descending($.size).first();`
* `.last()` -> Działa analogicznie do `.first()`, ale zwraca ostatni element ze zbioru. Jeżeli zbiór jest pusty, interpreter generuje błąd czasu wykonania `ValueError`. 
* `.take_first(int count)` -> Zwraca nowy obiekt `Fileset` zawierający maksymalnie `count` pierwszych elementów ze zbioru. Jeśli zbiór posiada mniej elementów niż żądana liczba, zwraca wszystkie dostępne. W przypadku przekazania `count` < 0 generowany jest błąd czasu wykonania `ValueError`.
  * *Przykład:* `top_10 = movies.order_descending($.size).take_first(10);`
* `.take_last(int count)` -> Działa analogicznie do `.take_first()` - zwraca nowy obiekt `Fileset` zawierający co najwyżej `count` ostatnich elementów ze zbioru.
* `.each(dollar_expression)` -> Wykonuje podane wyrażenie dla każdego elementu w zbiorze. Metoda ta nie zwraca wartości. Metoda nie gwarantuje atomowości - jeśli podczas operacji wywoływanej na elemencie wystąpi błąd (np. konflikt przy `.copy_to()`), elementy przetworzone wcześniej pozostaną w zmienionym stanie.
  * *Przykłady:* 
  `scripts.filter_files().where($.size < 10).each($.move_to("/archive"));`
  `scripts.filter_files().where($.size > 200).each(print($));`

#### 5.4. Metody obiektów File i Directory

Obiekty w języku Loon są wirtualnymi reprezentacjami ścieżek, które **nie muszą fizycznie istnieć w momencie ich tworzenia**. Odczyt ich właściwości (np. `.size`, `.path`) operuje wyłącznie na wirtualnym modelu w pamięci interpretera (właściwości rozmiaru dla nieistniejących plików zwrócą `0`). Umożliwia to projektowanie i operowanie na strukturach plików całkowicie w pamięci RAM, zanim zostaną one zmaterializowane.

Wywołanie poniższych metod operacyjnych (np. `.create()`, `.delete()`) wymusza jednak fizyczną interakcję z systemem plików. Jeśli metoda wymaga istnienia pliku (np. usunięcie), a plik nie istnieje (bądź został zmodyfikowany przez zewnętrzny proces), system operacyjny odrzuci to żądanie, a interpreter natychmiastowo wygeneruje błąd czasu wykonania `IOError`.

**Metody obiektu `Directory`:**
* `.up()` -> Zwraca nowy obiekt `Directory` reprezentujący fizyczny katalog nadrzędny. Wywołanie tej metody na logicznym katalogu głównym systemu plików (np. `/`) z racji braku rodzica powoduje natychmiastowe zgłoszenie błędu czasu wykonania `ValueError`.
* `.down(string child_name)` -> Zwraca nowy obiekt `Directory` reprezentujący podkatalog o podanej nazwie wewnątrz bieżącego katalogu.
    * Argument `child_name` musi być samą, niepustą nazwą folderu. Wartości `""`, `"."` i `".."` oraz znaki separatora ścieżki (np. `/` lub `\`) powodują błąd czasu wykonania `ValueError`.

**Metody wspólne dla `File` oraz `Directory`:**
* `.exists()` -> aktywnie odpytuje system operacyjny, czy fizyczny plik lub katalog znajdujący się pod zapisaną ścieżką istnieje na dysku w momencie wywołania tej metody. Zwraca `true`, jeśli istnieje, lub `false`, jeśli nie istnieje.
* `.create()` -> tworzy fizyczny byt na dysku na podstawie ścieżki zapisanej w obiekcie. Nie zwraca wartości.
    * Dla **`Directory`**: tworzy nowy, pusty folder (wraz ze wszystkimi brakującymi folderami nadrzędnymi, odpowiednik `mkdir -p`).
    * Dla **`File`**: tworzy nowy, pusty plik. Jeśli foldery nadrzędne w ścieżce nie istnieją, również zostaną automatycznie utworzone.
    * Jeśli jakikolwiek plik lub folder pod wskazaną ścieżką już istnieje w momencie wywołania tej metody, interpreter natychmiast zgłasza błąd czasu wykonania `IOError` w celu ochrony przed przypadkowym nadpisaniem istniejących danych.
* `.copy_to(string destination_path)` -> kopiuje element do wskazanego folderu docelowego. Zwraca nowy obiekt `File`/`Directory` reprezentujący kopię pod nową lokalizacją. W przypadku obiektu `Directory` operacja jest rekurencyjna - kopiowana jest cała zawartość katalogu. Jeśli folder docelowy nie istnieje, zostanie automatycznie utworzony. Jeśli element kopiowany nie istnieje lub w folderze docelowym istnieje już element o tej samej nazwie, interpreter zgłasza błąd czasu wykonania `IOError`.
* `.move_to(string destination_path)` -> przenosi element do wskazanego folderu docelowego. Zwraca nowy obiekt `File`/`Directory` reprezentujący element pod nową lokalizacją. W przypadku obiektu `Directory` operacja jest rekurencyjna - przenoszona jest cała zawartość katalogu. Jeśli folder docelowy nie istnieje, zostanie automatycznie utworzony. Jeśli przenoszony element nie istnieje lub jeśli w folderze docelowym istnieje już element o tej samej nazwie, interpreter zgłasza błąd czasu wykonania `IOError`.
* `.rename(string new_name)` -> zmienia nazwę pliku lub katalogu. Zwraca nowy obiekt `File`/`Directory` z zaktualizowaną nazwą. Przyjmuje wyłącznie nową nazwę bazową bez ścieżki nadrzędnej.
    * Wartości puste, `"."`, `".."` oraz znaki separatora ścieżki (np. `/` lub `\`) powodują błąd czasu wykonania `ValueError`.
    * Jeśli w danym katalogu istnieje już fizyczny plik lub folder o nazwie `new_name`, interpreter zgłasza błąd czasu wykonania `IOError`.
    * Jeżeli plik/katalog nie istnieje, operacja wygeneruje błąd czasu wykonania `IOError`.
* `.delete(bool permanent = false)` -> usuwa element. Zwraca nowy obiekt `File`/`Directory` będący snapshotem stanu po usunięciu (z właściwościami rozmiaru równymi `0`). Domyślnie (`permanent == false`) przenosi element do systemowego kosza. Flaga `permanent == true` usuwa dane trwale z pominięciem kosza. W przypadku obiektu `Directory` operacja usuwania jest zawsze rekurencyjna (katalog jest usuwany wraz ze swoją zawartością).

**Uwaga o typach zwrotnych:** Metoda `.exists()` zwraca `bool`. Metody `.up()` i `.down()` zwracają nowy obiekt `Directory`. Metody `.copy_to()`, `.move_to()`, `.rename()` i `.delete()` zwracają nowy obiekt `File` lub `Directory`. Jedynie `.create()` nie zwraca wartości, a próba przypisania jej wyniku do zmiennej wygeneruje **błąd semantyczny**.

**Uwaga:** Należy pamiętać, że standardowe systemy plików POSIX nie wspierają transakcyjności dla operacji masowych. Z tego powodu operacje rekurencyjne na folderach (`Directory`) wykonują się sekwencyjnie i **nie są atomowe**. Jeśli operacja (np. kopiowanie) powiedzie się dla pierwszych 50 plików, a przy 51. wystąpi błąd (np. brak miejsca na dysku), interpreter natychmiast przerwie dalsze działanie i zgłosi błąd czasu wykonania `IOError`. Pliki, które zostały już pomyślnie przetworzone przed wystąpieniem błędu, pozostaną w swoim nowym stanie.

---

### 6. Instrukcje sterujące

#### 6.1. Instrukcja warunkowa `if`

Pozwala na warunkowe wykonanie bloku kodu. Obsługuje również bloki `elif` dla alternatywnych warunków oraz blok `else` dla przypadku domyślnego.

* *Przykład (if / else):*
    ```
    pdfs = Fileset("/home/user/documents").where($.ext == ".pdf");
    
    # Niejawne rzutowanie Fileset na bool (sprawdzenie czy zbiór nie jest pusty)
    if (pdfs) {
        print("Znaleziono raporty. Kopiowanie...");
        foreach pdf in pdfs {
            pdf.copy_to("/mnt/backup/documents");
        }
    } else {
        print("Brak raportów w folderze.");
    }
    ```
* *Przykład (if / elif / else):*
    ```
    logs = Fileset("/var/log");
    log_count = logs.count;
    
    if (log_count > 1000) {
        print("Krytycznie przekroczono limit logów!");
        # ...
    } elif (log_count > 500) {
        print("Ostrzeżenie: Zbliżasz się do limitu logów.");
    } else {
        print("Liczba logów w normie.");
    }
    ```

#### 6.2. Pętla `while`

Wykonuje blok kodu tak długo, jak długo podany warunek ewaluuje do `true`.
* *Przykład:*
    ```
    temp_files = Fileset("/tmp");
    valid_input = false;
    
    while (!valid_input) {
        answer = input("Znaleziono pliki tymczasowe. Usunąć? (tak/nie): ");
        
        if (answer == "tak") {
            foreach f in temp_files {
                f.delete();
            }
            print("Pliki zostały usunięte.");
            valid_input = true;
        } elif (answer == "nie") {
            print("Operacja została anulowana.");
            valid_input = true;
        } else {
            print("Nierozpoznana komenda. Wpisz 'tak' lub 'nie'.");
        }
    }
    ```

#### 6.3. Pętla `foreach`

Dedykowana pętla do bezpiecznego iterowania po wszystkich obiektach znajdujących się wewnątrz zbioru `Fileset`. Próba użycia jakiegokolwiek innego typu po słowie kluczowym `in` zostanie wykryta przez interpreter oraz wygeneruje **błąd semantyczny**

* *Poprawne użycie pętli:*
    ```
    fileset = Fileset("/home/user/data");
    
    foreach item in fileset {
        # ...
    }
    ```

* *Niepoprawne użycie pętli:*
    ```
    fileset = 10;
    
    foreach item in fileset { # BŁĄD SEMANTYCZNY: fileset jest typu int
        # ...
    }
    ```

Zmienna iterująca jest widoczna wyłącznie wewnątrz bloku pętli, a po zakończeniu bloku pętli zostaje usunięta. 

* *Przykład:*
    ```
    fileset = Fileset("/home/user/data");
    
    foreach item in fileset {
        # ...
    }
    print(item);    # BŁAD SEMANTYCZNY: użycie iteratora poza pętlą
    ```

Ze względu na to, że język nie obsługuje przysłaniania zmiennych, identyfikator zmiennej iterującej musi być unikalny w stosunku do identyfikatorów już istniejących w aktualnym zasięgu. Użycie zadeklarowanej wcześniej zmiennej jako iteratora zostanie wykryte przez interpreter i wygeneruje **błąd semantyczny**.

* *Przykład:*
    ```
    item = "some_item";
    files = Fileset("/home/user/docs");

    # BŁĄD SEMANTYCZNY: użycie zadeklarowanego wcześniej identyfikatora jako iteratora
    foreach item in files { 
        # ...
    }
    ```

Zmienne zadeklarowane poza blokiem pętli są widoczne i modyfikowalne wewnątrz niego.

* *Przykład:*
    ```
    total_size = 0;
    files = Fileset("/home/user/data");

    foreach item in files {
        if (item is File) {
            total_size += item.size;
        }
    }

    # Wartość total_size zostanie zaktualizowana zgodnie z instrukcjami zawartymi w pętli
    print("Całkowity rozmiar plików: ", total_size, " bajtów"); 
    ```

Zmienne zadeklarowane wewnątrz bloku pętli są usuwane po zakończeniu działania pętli, próba odwołania się do takiej zmiennej poza blokiem pętli wygeneruje **błąd semantyczny**.

* *Przykład:*
    ```
    files = Fileset("/home/user/data");

    foreach item in files {
        internal_variable = 123;
        # ...
    }

    # BŁĄD SEMANTYCZNY: użycie zmiennej wewnętrznej poza jej blokiem
    print(internal_variable);
    ```

Ponieważ zbiór `Fileset` może zawierać zarówno pliki, jak i katalogi, próba odwołania się w pętli do właściwości specyficznej tylko dla jednego z tych typów (np. `.size` dla pliku) podczas przetwarzania obiektu typu `Directory`, zakończy się natychmiastowym przerwaniem skryptu i wygenerowaniem **błędu semantycznego**.

Aby bezpiecznie operować na specyficznych właściwościach, język oferuje dwa podejścia:
1. **Filtrowanie zbioru przed pętlą:** Użycie metody `.filter_files()` gwarantuje, że w momencie rozpoczęcia iteracji zbiór zawiera wyłącznie pliki.
2. **Weryfikacja typu "w locie":** Język wspiera operator `is`. Programista może użyć wewnątrz pętli instrukcji warunkowej (np. `if (item is File)`), aby przed odwołaniem się do atrybutów upewnić się, z jakim typem fizycznie ma do czynienia w danej iteracji.

* *Przykład:*
    ```
    fileset = Fileset("/home/user/data");
    
    foreach item in fileset {
        print("Przetwarzam: ", item.name); # Dostępne zawsze
        
        if (item is File) {
            # Wewnątrz tego bloku mamy pewność, że odwołanie do .size jest bezpieczne
            print("Rozmiar pliku: ", item.size, " bajtów"); 
        } 
        elif (item is Directory) {
            print("To jest podkatalog!");
        }
    }
    ```

#### 6.4. Instrukcje skoku

Język wspiera instrukcje pozwalające na modyfikację standardowego przepływu wewnątrz pętli `while` oraz `foreach`. Próba użycia tych słów kluczowych poza blokiem pętli zostanie natychmiast zablokowana przez interpreter i wygeneruje **błąd semantyczny**.

* **`break`**: Natychmiast przerywa działanie całej (najbardziej zagnieżdżonej) pętli. Wykonywanie programu jest wznawiane od pierwszej instrukcji znajdującej się bezpośrednio za blokiem pętli.
    * *Przykład:*
        ```
        project_files = Fileset("/home/user/project", -1).filter_files();
        requires_cleanup = false;
        
        foreach file in project_files {
            if (file.ext == ".tmp" or file.ext == ".bak") {
                requires_cleanup = true;
                break;
            }
        }
        
        if (requires_cleanup) {
            print("Wykryto pliki śmieci w projekcie. Wymagane czyszczenie.");
        }
        ```

* **`continue`**: Przerywa jedynie bieżącą iterację pętli i natychmiast wymusza przejście do następnej iteracji. W przypadku pętli `while` następuje ponowna ewaluacja warunku, a w pętli `foreach` - pobranie kolejnego elementu ze zbioru.
    * *Przykład:*
        ```
        logs = Fileset("/var/log").filter_files();
        
        foreach log in logs {
            if (log.size == 0) {
                continue;
            }
            
            print("Przetwarzanie logu: ", log.name, " o rozmiarze ", log.size, " bajtów.");
            # ... 
        }
        ```

#### 6.5. Blok `try/catch`

Mechanizm pozwalający na przechwytywanie i obsługę błędów czasu wykonania (np. wygenerowanych podczas operacji dyskowych) bez przerywania działania całego skryptu. 

* Jeśli wewnątrz bloku `try` wystąpi błąd, wykonywanie tego bloku jest natychmiast przerywane, a sterowanie przechodzi do odpowiedniego bloku `catch`. 
* Język obsługuje wielokrotne bloki `catch` z filtrowaniem błędu. Programista może zawęzić blok do konkretnego kodu błędu używając składni `catch (error == ErrorCode)`. 
* Filtrowanie to opiera się na niejawnej konwersji operatora `==` - przyrównanie obiektu `Error` do literału wyliczeniowego automatycznie sprawdza właściwość `.code` (zgodnie z tabelą operatorów). Dzięki temu zmienna wewnątrz bloku pozostaje nienaruszonym, pełnoprawnym obiektem typu `Error`, co pozwala na swobodny odczyt jej pozostałych atrybutów (np. `error.msg`, `error.source`).
* Nazwa zmiennej przechwytującej wewnątrz nawiasów jest dowolna (np. `err`, `error`), jednak interpreter rygorystycznie wymaga, aby była ona identyczna we wszystkich blokach `catch` przypisanych do tego samego bloku `try`. Złamanie tej zasady wygeneruje **błąd semantyczny**.
* Ogólny blok `catch (error)` (bez operatora `==`) pełni rolę "fallbacku" dla wszystkich pozostałych, niewymienionych wcześniej błędów. Jeśli programista go używa, **musi** on znajdować się na samym końcu łańcucha bloków `catch`, w przeciwnym razie interpreter wygeneruje **błąd semantyczny**.
* Interpreter automatycznie i niejawnie nada zadeklarowanej zmiennej typ `Error` oraz wstrzyknie do niej obiekt błędu. Zmienna ta jest widoczna tylko wewnątrz danego bloku `catch`.
* Mechanizm przechwytuje **wyłącznie** błędy czasu wykonania. Błędy leksykalne, składniowe i semantyczne to błędy krytyczne, które zawsze przerywają analizę i działanie skryptu.
* Zmienne zadeklarowane wewnątrz bloku `try` **nie są dostępne** w blokach catch. 

* *Przykład:*
    ```
    try {
        cfg = Directory("/etc/app/config");
        cfg.delete();
        print("Katalog konfiguracyjny został pomyślnie usunięty.");
    } catch (err == PermissionError) {
        print("Błąd: Brak uprawnień do operacji na plikach.");
        print("Źródło awarii: ", err.source);
    } catch (err == IOError) {
        print("Błąd: Katalog nie istnieje lub został zablokowany.");
    } catch (err) {
        print("Wystąpił nieoczekiwany błąd [" + err.code as string + "]: ", err.msg);
    }
    ```

---

### 7. Obsługa błędów

Proces analizy i wykonywania skryptu w języku został podzielony na fazy. Pierwsze napotkane naruszenie reguł natychmiastowo przerywa cały proces.

* **Faza analizy wstępnej (Leksykalna i Składniowa):** Wszystkie błędy wykryte na tym etapie (np. nierozpoznany znak, brak średnika, próba redefinicji istniejącej funkcji) są traktowane jako krytyczne. W przypadku napotkania nieprawidłowości, dany moduł (Lexer lub Parser) natychmiastowo przerywa pracę i zgłasza wewnętrzny wyjątek. Główny proces uruchomieniowy przechwytuje go, loguje komunikat na standardowe wyjście błędów i kończy działanie. Skrypt, w którym wykryto błąd na etapie analizy wstępnej, nigdy nie przejdzie do fazy wykonania.

* **Faza wykonania:** Podczas fizycznego przechodzenia po drzewie obiektów, interpreter na bieżąco wyłapuje błędy semantyczne (np. niezgodność typów) oraz generuje błędy czasu wykonania. Każdy błąd semantyczny oraz każdy nieobsłużony przez blok `try/catch` błąd czasu wykonania natychmiastowo i bezwarunkowo przerywa działanie programu.

Komunikaty o błędach zgłaszane przez interpreter na standardowe wyjście błędów są ustandaryzowane i zawsze wskazują dokładną lokalizację problemu.

#### 7.1. Błędy leksykalne

Wykrywane przez Lexer, gdy ciąg znaków nie pasuje do żadnego zdefiniowanego tokenu.
* *Przykład błędu:* Niezamknięty cudzysłów.
* *Przykładowy komunikat:* `[Lexical Error] Line 12, Column 15: Unterminated string.`

#### 7.2. Błędy składniowe

Wykrywane przez Parser, gdy ułożenie tokenów narusza gramatykę EBNF języka, lub gdy na poziomie struktury globalnej naruszono zasady unikalności (redefinicja funkcji lub typu wyliczeniowego).
* *Przykłady błędów:* Brakujący nawias zamykający w instrukcji `if`, brak średnika, próba ponownego zadeklarowania istniejącej funkcji lub typu wyliczeniowego, zduplikowanie nazwy składowej lub wartości liczbowej wewnątrz typu wyliczeniowego.
* *Przykładowe komunikaty:*
  * `[Syntax Error] Line 4, Column 30: Expected ')', but found '{'.`
  * `[Syntax Error] Line 10, Column 1: Redefinition of identifier 'Status'.`
  * `[Syntax Error] Line 4, Column 5: Duplicate item name 'RED' in enum 'Color'.`
  * `[Syntax Error] Line 5, Column 5: Duplicate item value 0 in enum 'Color' (item 'RED').`

#### 7.3. Błędy semantyczne

Wykrywane przez interpreter w trakcie ewaluacji zbudowanego drzewa obiektów. Składnia jest poprawna, ale kod narusza zasady logiki i bezpieczeństwa języka.
* *Przykłady błędów:* Niezgodność typów w wyrażeniach arytmetycznych, próba nadpisania wbudowanego identyfikatora (np. wbudowanej funkcji systemowej), próba użycia instrukcji `break` poza pętlą, czy próba sortowania zbioru po typie logicznym (`bool`).
* *Przykładowe komunikaty:*
  * `[Semantic Error] Line 22, Column 5: Cannot apply '+' to types 'Fileset' and 'int'.`
  * `[Semantic Error] Line 8, Column 1: Redefinition of built-in identifier: 'print'.`
  * `[Semantic Error] Line 30, Column 9: 'break' statement must be inside a loop.`
  * `[Semantic Error] Line 45, Column 20: Order key must evaluate to 'int', 'float', or 'string', got 'bool'.`

#### 7.4. Błędy czasu wykonania

Wykrywane w trakcie ewaluacji poprawnie zbudowanego drzewa dokumentu. Są to jedyne błędy, które generują obiekt `Error` i mogą zostać przechwycone przez instrukcję `try/catch`. Jeśli wystąpią poza blokiem `try`, bezwarunkowo przerywają działanie programu.

Język standaryzuje błędy czasu wykonania za pomocą 6 wbudowanych literałów wyliczeniowych, które pod spodem posiadają przypisane na sztywno kody systemowe:

| Literał | Kod systemowy | Kiedy występuje? |
| :--- | :---: | :--- |
| `ValueError` | **`1`** | Błędy logiczne w argumentach: nieudane rzutowanie typu (np. `"abc" as int`), niedozwolone znaki w nazwie pliku (np. w metodzie `.rename()`), przekazanie ujemnej liczby do metody `.take_first()` lub wywołanie metody `.first()` na pustym zbiorze `Fileset`. |
| `PermissionError` | **`2`** | Próba modyfikacji, usunięcia lub odczytu pliku/katalogu bez odpowiednich uprawnień systemu operacyjnego. |
| `IOError` | **`3`** | Błędy interakcji z dyskiem: fizyczny brak podanej ścieżki, blokada pliku przez inny proces, modyfikacja dysku przez zewnętrzny proces w trakcie działania skryptu. |
| `LimitExceeded` | **`4`** | Osiągnięcie maksymalnej głębokości rekurencji (domyślnie 1000) przy przechodzeniu po drzewie obiektów lub głębokich strukturach katalogów. |
| `ArithmeticError` | **`5`** | Przepełnienie zakresu zmiennej (Overflow) lub matematyczna próba dzielenia przez zero. |
| `UnknownError` | **`99`** | Pozostałe, niesklasyfikowane błędy. |

*Przykładowe komunikaty:*
* `[Runtime Error] Line 45: <Error [ArithmeticError]: division by zero>`
* `[Runtime Error] Line 19: <Error [PermissionError]: Permission denied for '/root/config'.>`
* `[Runtime Error] Line 52: <Error [ValueError]: Cannot call 'first()' on an empty Fileset.>`

---

### 8. Struktura programu, uruchomienie i wejście/wyjście

* Cały kod wykonywalny (logika, przypisania zmiennych, pętle) musi znajdować się wewnątrz definicji funkcji. Język **nie dopuszcza** zmiennych globalnych. Jedynymi dozwolonymi strukturami na poziomie pliku są deklaracje funkcji oraz definicje typów wyliczeniowych. Język zabrania również tworzenia funkcji zagnieżdżonych oraz zagnieżdżonych definicji typów wyliczeniowych.

* Interpreter jest aplikacją konsolową. Aby wykonać logikę zawartą w skrypcie, użytkownik musi wywołać interpreter, wskazując plik źródłowy, nazwę funkcji (stanowiącą punkt wejścia) oraz ewentualne argumenty, które ta funkcja przyjmuje.

*Format wywołania:*
`python3 main.py <plik.loon> <nazwa_funkcji> [argument1] [argument2] ...`

*Przykłady uruchomienia:*
* Uruchomienie funkcji `cleanup_logs` z argumentem ścieżki:
  `python3 main.py tasks.loon cleanup_logs "/var/log/app"`
* Uruchomienie bezargumentowej funkcji `show_help`:
  `python3 main.py tasks.loon show_help`

* Jeśli użytkownik uruchomi interpreter podając wyłącznie ścieżkę do pliku `.loon` (bez wskazania punktu wejścia), program nie wykona żadnego kodu. Zamiast tego przeanalizuje plik i wypisze na standardowe wyjście czytelną listę wszystkich dostępnych w skrypcie funkcji wraz z ich sygnaturami (typami przyjmowanych parametrów oraz typem zwracanym).

*Format wywołania:* 
`python3 main.py <plik.loon>`
  
Oczekiwane wyjście (stdout):
```
Functions defined in tasks.loon:
- log_event(string msg, LogLevel level)
- check_depth(int current) int
- cleanup_logs(string path) bool
```

* Ze względu na specyfikę wiersza poleceń systemu operacyjnego, funkcje wywoływane bezpośrednio z konsoli mogą przyjmować wyłącznie argumenty wbudowanych typów prostych (`string`, `int`, `float`, `bool`). Wszystkie argumenty przekazywane przy uruchamianiu skryptu są mapowane na parametry wywoływanej funkcji ściśle pozycyjnie (kolejno od lewej do prawej). Z tego względu, w przypadku funkcji posiadających parametry opcjonalne (z wartościami domyślnymi), pominięcie jednego z nich wymaga pominięcia również wszystkich kolejnych.
* Argumenty przekazane w konsoli jako tekst są automatycznie rzutowane przez interpreter na typy zgodne z sygnaturą wywoływanej funkcji (np. argument `"15"` zostanie rzutowany na `int`, jeśli funkcja takiego oczekuje).
* Jeszcze przed uruchomieniem głównej logiki skryptu, interpreter waliduje parametry podane w konsoli. Operacja zostanie natychmiast przerwana, jeśli:
  * Liczba podanych w konsoli argumentów jest większa niż liczba parametrów funkcji lub mniejsza niż liczba wymaganych (nieposiadających wartości domyślnych) parametrów (interpreter zgłosi **błąd semantyczny**).
  * Użytkownik spróbuje wywołać jako punkt wejścia funkcję, która w swojej sygnaturze wymaga przyjęcia argumentu typu złożonego lub wyliczeniowego, np. `File`, `Directory`, `Fileset` lub `Error` (interpreter zgłosi **błąd semantyczny**).
  * Rzutowanie tekstu z konsoli na wymagany typ prosty zakończy się niepowodzeniem, np. próba przekazania ciągu `"abc"` do parametru typu `int` (interpreter zgłosi **błąd semantyczny**).

---

### 9. Formalna specyfikacja języka

Specyfikacja gramatyki została podzielona na dwie warstwy: poziom leksyki oraz poziom składni. Do zapisu obydwu poziomów wykorzystano notację EBNF.

#### 9.1. Poziom leksyki

Poniższe produkcje definiują tokeny rozpoznawane przez analizator leksykalny. Białe znaki (spacje, tabulacje, znaki nowej linii) są przez lekser ignorowane, z wyjątkiem ich występowania wewnątrz ciągów tekstowych.

```ebnf
identifier      = "$" | ( letter, { letter | digit | "_" } ) ;

int_literal     = "0" | (non_zero_digit, { digit }) ;
float_literal   = int_literal, ".", digit, { digit } ;
string_literal  = '"', { string_char }, '"' ;
bool_literal    = "true" | "false" ;

keyword         = "if" | "elif" | "else" | "while" | "foreach" | "in" 
                | "break" | "continue" | "try" | "catch" 
                | "return" | "and" | "or" | "as" | "is" | "enum";

operator        = "+" | "-" | "*" | "/" | "==" | "!=" 
                | "<" | "<=" | ">" | ">=" | "!" | "="
                | "+=" | "-=" | "*=" | "/=" ;

punctuation     = "(" | ")" | "{" | "}" | "," | ";" | "." ;

comment         = "#", { ? any UTF-8 character except newline ? } ;

string_char     = escape_char | ? any UTF-8 character except '"' and newline ? ;
escape_char     = '\"' | '\\' | '\n' | '\t' ;

digit           = "0" | non_zero_digit ;
non_zero_digit  = "1" | "2" | "3" | "4" | "5" | "6" | "7" | "8" | "9" ;
letter          = "[a-z]" | "[A-Z]" ;
```

#### 9.2. Poziom składni

Poniższe produkcje definiują gramatykę bezkontekstową języka, wykorzystywaną przez analizator składniowy do budowy docelowego drzewa dokumentu.

```
program                 = { global_declaration } ;
global_declaration      = enum_def | function_def ;

enum_def                = "enum", identifier, "{", enum_item, { ",", enum_item }, "}" ;
enum_item               = identifier, [ "=", [ "-" ], int_literal ] ;

function_def            = identifier, "(", [ parameters ], ")", [ identifier ], block ;
parameters              = parameter, { ",", parameter } ;
parameter               = identifier, identifier, [ "=", logic_or ] ;

block                   = "{", { statement }, "}" ;

statement               = block
                        | if_stmt
                        | while_stmt
                        | foreach_stmt
                        | try_catch_stmt
                        | return_stmt
                        | break_stmt
                        | continue_stmt
                        | assignment_statement ;

if_stmt                 = "if", "(", logic_or, ")", block, 
                        { "elif", "(", logic_or, ")", block }, 
                        [ "else", block ] ;
                   
while_stmt              = "while", "(", logic_or, ")", block ;

foreach_stmt            = "foreach", identifier, "in", logic_or, block ;

try_catch_stmt          = "try", block, catch_block, { catch_block } ;
catch_block             = "catch", "(", identifier, [ "==", identifier ], ")", block ;

return_stmt             = "return", [ logic_or ], ";" ;
break_stmt              = "break", ";" ;
continue_stmt           = "continue", ";" ;

assignment_statement    = postfix, [ assignment_op, logic_or ], ";" ; 
assignment_op           = "=" | "+=" | "-=" | "*=" | "/=" ;

logic_or                = logic_and, { "or", logic_and } ;
logic_and               = equality,  { "and", equality } ;
equality                = relational, [ ("==" | "!="), relational ] ;
relational              = additive,   [ ( ("<" | "<=" | ">" | ">="), additive ) | ( "is", identifier ) ] ;
additive                = multiplicative, { ("+" | "-"), multiplicative } ;
multiplicative          = unary, { ("*" | "/"), unary } ;
unary                   = [ "-" | "!" ], cast ;
cast                    = postfix, { "as", identifier } ;

postfix                 = base_expr, { ".", identifier, [ "(", [ arguments ], ")" ] } ;

base_expr               = literal 
                        | "(", logic_or, ")" 
                        | identifier, [ "(", [ arguments ], ")" ] ;

arguments               = logic_or, { ",", logic_or } ;

literal                 = int_literal 
                        | float_literal 
                        | bool_literal 
                        | string_literal ;
```            

#### 9.3. Przykładowy skrypt

Skrypt porządkuje pliki z katalogu `./inbox`: przenosi dokumenty do `./archive`, trwale usuwa pliki tymczasowe i wyświetla podsumowanie.

```
enum Category {
    IMPORTANT,
    TEMP,
    OTHER
}

classify(File f) Category {
    if (f.ext == ".pdf" or f.ext == ".docx") {
        return Category.IMPORTANT;
    } elif (f.ext == ".tmp" or f.ext == ".log") {
        return Category.TEMP;
    } else {
        return Category.OTHER;
    }
}

print_stats(Fileset fs) {
    print("  Files: ", fs.count as string, ", Size: ", fs.size as string, " B");
}

main() {
    inbox = Fileset("./inbox", 1);
    files = inbox.filter_files();

    if (!files) {
        print("No files found in ./inbox.");
        return;
    }

    print("Before:");
    print_stats(files);

    largest = files.order_descending($.size).first();
    print("  Largest: ", largest.name, " (", largest.size as string, " B)");

    archived = 0;
    removed = 0;

    foreach f in files {
        cat = classify(f);
        if (cat == Category.IMPORTANT) {
            try {
                f.move_to("./archive");
                archived += 1;
            } catch (err == PermissionError) {
                print("Permission denied: ", f.name);
            } catch (err == IOError) {
                print("I/O error: ", f.name);
            }
        } elif (cat == Category.TEMP) {
            try {
                f.delete(true);
                removed += 1;
            } catch (err == PermissionError) {
                print("Cannot delete: ", f.name);
            }
        }
    }

    print("Done. Archived: ", archived as string, ", Removed: ", removed as string);
}
```

---

### 10. Architektura i sposób realizacji

Interpreter języka Loon został zaprojektowany w oparciu o architekturę potokową - kod przechodzi przez kolejne moduły, co pozwala na wyraźne oddzielenie analizy strukturalnej od fizycznego wykonania.

1. **Czytnik strumienia (Stream Reader):** Odpowiada za dostarczanie lekserowi znaków UTF-8 wraz z ich pełną lokalizacją. Czytnik śledzi jednocześnie trzy parametry: indeks bezwzględny (offset od początku strumienia) oraz współrzędne czytelne dla człowieka (numer wiersza i kolumny). Implementuje metodę `peek()`, która jest niezbędna do rozpoznawania literałów zmiennoprzecinkowych (pozwala sprawdzić, czy po znaku `.` następuje cyfra, bez jego konsumowania).
2. **Analizator leksykalny (Lexer):** Realizuje proces leniwej tokenizacji, w trakcie którego tokeny są dopasowywane do możliwie najdłuższego ciągu znaków. Produkowane przez niego obiekty klasy Token przechowują typ, wartość oraz precyzyjną lokalizację (linia/kolumna). Po napotkaniu pierwszego błędu (np. nierozpoznanego znaku lub niezamkniętego cudzysłowu) Lexer natychmiastowo przerywa pracę i zgłasza błąd leksykalny.
3. **Analizator składniowy (Parser):** Przetwarza strumień tokenów zgodnie z gramatyką EBNF i buduje drzewo obiektów, przerywa analizę przy pierwszej napotkanej usterce oraz zgłasza błąd składniowy. Na tym etapie realizowana jest również weryfikacja unikalności funkcji, a także unikalności typów wyliczeniowych oraz ich pól wewnętrznych.
4. **Interpreter:** Odpowiada za jednoczesną walidację logiki i fizyczne wykonanie skryptu. Przechodzi po węzłach wygenerowanego drzewa obiektów, wykorzystując wzorzec projektowy Visitor. W każdym odwiedzanym węźle interpreter weryfikuje na bieżąco reguły semantyczne:
   * Realizuje lokalną inferencję typów (oraz niejawnie nadaje typ `Error` zmiennym w blokach `catch`) i sprawdza ich zgodność w wyrażeniach.
   * Weryfikuje obowiązkową inicjalizację zmiennych, poprawność zasięgów oraz waliduje reguły L-Value (blokada przypisań do wyników funkcji lub właściwości tylko do odczytu, np. `.size`).
   * Chroni wbudowane identyfikatory (funkcje `print`, `input`, literały błędów np. `IOError`) przed nadpisaniem.
   * Waliduje strukturę łańcuchów `try/catch` (wymusza identyczną nazwę zmiennej przechwytującej, blokuje duplikaty kodów błędów w kolejnych blokach `catch` oraz upewnia się, że fallback znajduje się na końcu łańcucha, zapobiegając powstawaniu martwego kodu).
   * Podczas ewaluacji wyrażeń strumieniowych na zbiorach `Fileset`, Visitor dynamicznie zarządza niejawnym zasięgiem. Na czas trwania ewaluacji wyrażenia wstrzykuje do lokalnego kontekstu wywołania referencję `$` wskazującą na aktualnie przetwarzany element, nadzorując, by symbol ten nie był używany nigdzie poza tym kontekstem.

---

### 11. Struktury danych i formy pośrednie

W całym potoku przetwarzania skryptu wykorzystywane są następujące struktury danych i formy pośrednie:

1. **Token:** Podstawowa struktura leksykalna. Przechowuje typ jednostki (np. `IF`, `IDENTIFIER`, `INT_LITERAL`), jej wartość oraz trzy parametry lokalizacji (offset, linia, kolumna), co umożliwia precyzyjne wskazywanie miejsca błędu.
2. **Drzewo Obiektów:** Kluczowa struktura danych reprezentująca hierarchiczną strukturę skryptu. Parser zamienia strumień tokenów bezpośrednio na to drzewo, w którym każdy węzeł odpowiada konkretnemu elementowi składniowemu - np. instrukcji sterującej, definicji funkcji czy złożonemu wyrażeniu logiczno-arytmetycznemu.
3. **Środowisko wykonania:** Struktura oparta na stosie słowników. Globalny zasięg przechowuje typy wyliczeniowe i funkcje, natomiast każde wywołanie funkcji tworzy nowy kontekst wywołania (`CallContext`) z własnym słownikiem zmiennych lokalnych. Pozwala na szybkie wyszukiwanie wartości oraz prawidłowe rozwiązywanie zasięgów. Służy również do tymczasowego wstrzykiwania niejawnego kontekstu podczas ewaluacji wyrażeń strumieniowych.
4. **Zbiory Fileset:** Wewnętrznie implementowane jako słownik indeksowany absolutną ścieżką pliku, która jednocześnie gwarantuje unikalność elementów. Zbiory zgodnie z założeniami języka są niemutowalne - każda operacja "modyfikująca" zbiór (filtrowanie, sortowanie, selekcja) zwraca nowy obiekt, pozostawiając oryginał nienaruszony. Domyślny porządek iteracji jest alfabetyczny po absolutnej ścieżce i wyznaczany leniwie - posortowana lista jest obliczana dopiero przy pierwszym odczycie. Jeżeli nowy obiekt `Fileset` powstaje na bazie innego (już posortowanego) obiektu, wówczas dziedziczy on niestandardowy porządek obiektu bazowego.
5. **Obiekty File i Directory:** Wewnętrznie implementowane jako lekkie, niemutowalne struktury danych. Przechowują wyłącznie zwalidowaną ścieżkę absolutną oraz metadane z momentu utworzenia (np. rozmiar w bajtach). Obiekty te celowo nie utrzymują aktywnych deskryptorów w systemie operacyjnym, co całkowicie eliminuje problem wycieków zasobów.
6. **Obiekty Error i Wartości Wyliczeniowe:** Wewnętrznie implementowane jako lekkie, niemutowalne struktury. Wartości wyliczeniowe przechowują bezpośrednie mapowanie na indeksy liczbowe (`int`), co pozwala na błyskawiczne operacje logiczne i rzutowanie. Obiekt `Error` agreguje w sobie kod błędu (referencję do wartości wyliczeniowej), tekstowy komunikat oraz informację o źródle awarii, stanowiąc zunifikowany nośnik informacji w blokach `try/catch`.

---

### 12. Sposób testowania

1. **Testy jednostkowe:**
    * `test_stream_reader.py`: weryfikuje poprawność iteracji po kolejnych znakach, prawidłowe działanie metody `.peek()`, wykrywanie końca strumienia, obsługę edge-caseów (np. pusty ciąg znaków), obsługę `\r\n`, poprawne wyznaczanie offsetu dla znaków wielobajtowych.
    * `test_lexer.py`: weryfikuje poprawne dzielenie kodu źródłowego na tokeny, prawidłowe śledzenie ich pozycji, wykrywanie przypadków błędnych, takich jak niedozwolone znaki, przekroczone limity długości/wartości czy niezamknięty cudzysłów.
    * `test_parser.py`: weryfikuje budowanie drzewa obiektów zgodnie z gramatyką obejmując zarówno poprawne konstrukcje składniowe, jak i przypadki błędne (np. brakujące tokeny, nieprawidłowa struktura, zduplikowane nazwy funkcji).
2. **Testy integracyjne:** 
    * `test_lexer_parser_integration.py`: weryfikuje współdziałanie Lexera i Parsera na bardziej złożonych fragmentach kodu - pełne definicje typów wyliczeniowych, łańcuchy wywoań metod i dostępu do właściwości, złożone wyrażenia logiczne.
    * `test_loon_cli_args.py`: weryfikuje konwersję argumentów przekazanych z linii poleceń na docelowe typy wbudowane (`string`, `int`, `float`, `bool`), stosowanie wartości domyślnych dla parametrów opcjonalnych oraz wykrywanie błędów wywołania (np. niewłaściwa liczba argumentów).
    * `test_loon_core.py`: weryfikuje reguły semantyczne - lokalną inferencję typów oraz ich "zamrażanie", deklarację i zasięgi zmiennych, ochronę identyfikatorów wbudowanych oraz symbolu `$`, poprawność definiowania i wywoływania funkcji (weryfikacja typów i liczby argumentów, zgodności zwracanych wartości z deklarowanym typem oraz limitów rekurencji).
    * `test_loon_directory.py`: weryfikuje zachowanie obiektu `Directory` - niemutowalność, właściwości obiektu, normalizację ścieżek, nawigację metodami `.up()` i `.down()` oraz poprawność działania operacji dyskowych (`.create()`, `.rename()`, `.copy_to()`, `.move_to()`, `.delete()`) wraz z wykrywaniem konfliktów oraz błędnych wywołań.
    * `test_loon_enum.py`: weryfikuje obsługę typów wyliczeniowych - deklarację wyłącznie w zasięgu globalnym, dostęp do wartości przez notację kropkową, poprawne przypisanie wartości oraz wykrywanie redefinicji.
    * `test_loon_file.py`: weryfikuje zachowanie obiektu `File` - niemutowalność, właściwości obiektu (`name`, `ext`, `fullname`, `size`, `allocated_size`), normalizację ścieżek, semantykę zwracanych obiektów oraz poprawność operacji dyskowych (`.create()`, `.copy_to()`, `.move_to()`, `.rename()`, `.delete()`) wraz z wykrywaniem konfliktów i błędnych wywołań.
    * `test_loon_fileset.py`: weryfikuje zachowanie obiektu `Fileset` - poprawność skanowania katalogów z różnymi wartościami `max_depth`, kolejność alfabetyczną, właściwości (`count`, `size`, `allocated_size`), niemutowalność wszystkich operacji filtrujących oraz selekcyjnych (`.filter_files()`, `.filter_dirs()`, `.where()`, `.order_ascending()`, `.order_descending()`, `.first()`, `.last()`, `.take_first()`, `.take_last()`, `.each()`) wraz z obsługą dowiązań symbolicznych i wykrywaniem błędnych wywołań.
    * `test_loon_foreach.py`: weryfikuje pętlę `foreach` - kolejność iteracji, brak wykonania ciała dla pustego zbioru, błąd semantyczny dla typu innego niż `Fileset`, zasięg zmiennej iteratora, modyfikację zmiennych zewnętrznych wewnątrz ciała oraz zachowanie instrukcji `break`, `continue` i `return`.
    * `test_loon_fs.py`: weryfikuje zachowanie operacji dyskowych w warunkach błędnych - brak atomowości operacji na katalogach (`.copy_to()`, `.move_to()`, `.delete()`) oraz wykrywanie błędów uprawnień (`PermissionError`) dla wszystkich operacji dyskowych na obiektach `File` i `Directory`.
    * `test_loon_if.py`: weryfikuje instrukcję `if/elif/else` - poprawne wykonanie gałęzi, zagnieżdżone warunki, niejawną konwersję na `bool` dla typów wbudowanych (`int`, `float`, `string`, `File`, `Directory`, `Fileset`) oraz błąd semantyczny przy użyciu wartości wyliczeniowej jako warunku.
    * `test_loon_io.py`: weryfikuje wbudowane funkcje `print` i `input` - wypisywanie wartości wszystkich typów, reprezentację tekstową obiektów złożonych (`File`, `Directory`, `Fileset`, `Error`) oraz obsługę funkcji `input`.
    * `test_loon_operations.py`: weryfikuje operatory i rzutowanie - arytmetykę całkowitą i zmiennoprzecinkową z promocją typów, dzielenie przez zero, operatory porównania, operator `is`, wyrażenia logiczne `and` i `or`, konkatenację stringów, rzutowanie `as` na wszystkie obsługiwane typy docelowe (w tym tożsamościowe) oraz wykrywanie niedozwolonych rzutowań i błędnych wyrażeń złożonych.
    * `test_loon_primitives.py`: weryfikuje zachowanie typów prymitywnych - przekroczenie zakresu `int` i `float`, niejawną promocję `int` -> `float`, niejawną konwersję na `bool` dla typów prymitywnych i złożonych.
    * `test_loon_while.py`: weryfikuje pętlę `while` - niejawną konwersję warunku na `bool`, instrukcje `break`, `continue` i `return` (w tym zachowanie w pętlach zagnieżdżonych).
    * `test_program_listing.py`: weryfikuje generowanie listy sygnatur funkcji zdefiniowanych w skrypcie.
    * `test_try_catch.py`: weryfikuje mechanizm `try/catch` - dostęp do właściwości obiektu błędu (`.msg`, `.source`, `.code`), dopasowywanie bloków `catch` do konkretnych kodów błędów, blok fallback, łańcuchy wielu bloków `catch`, zagnieżdżone konstrukcje `try/catch`, wykrywanie duplikatów kodów błędów, niespójnych nazw zmiennych przechwytujących oraz zasięg zmiennych wewnątrz bloków `catch`.
