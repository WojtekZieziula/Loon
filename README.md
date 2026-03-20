### 1. Typy danych i Zmienne

Język charakteryzuje się statycznym i silnym typowaniem - każda zmienna w momencie deklaracji musi mieć jawnie określony typ, a interpreter rygorystycznie pilnuje zgodności typów podczas przypisywania i wykonywania operacji (jednak w celu zapewnienia większej elastyczności i zwiększenia wygody użytkownika zdefiniowana została zamknięta lista dozwolonych, niejawnych konwersji).

#### 1.1. Wbudowane typy danych

Język operuje na 6 podstawowych typach danych:

1. **`int`** 
   * Reprezentuje 64-bitową liczbę całkowitą ze znakiem (zakres od `-9 223 372 036 854 775 808` do `9 223 372 036 854 775 807`). 
   * Próba przypisania wartości przekraczającej ten zakres lub wynik operacji arytmetycznej przekraczający ten zakres skutkuje zgłoszeniem błędu semantycznego (Overflow) i przerwaniem wykonywania programu.

2. **`float`** 
   * Reprezentuje 64-bitową liczbę zmiennoprzecinkową podwójnej precyzji (zgodnie ze standardem IEEE 754, zakres od ok. `±2.23e-308` do `±1.80e+308`). 
   * **Rzutowanie niejawne:** Język dopuszcza bezpieczną promocję typu `int` na `float` w wyrażeniach arytmetycznych (np. dodanie `int + float` zwróci `float`).

3. **`bool`** 
   * Przyjmuje wyłącznie wartości `true` lub `false`.
   * **Rzutowanie niejawne:** Dla wygody programisty język dopuszcza niejawne rzutowanie wewnątrz warunków instrukcji `if` oraz `while`:
      * Typy liczbowe (`int`, `float`) - wartość `0` (lub `0.0`) ewaluuje do `false`, każda inna do `true`.
      * Typ `string` - pusty ciąg znaków `""` ewaluuje do `false`, każdy inny do `true`.
      * Typ `Fileset` - pusty zbiór (`.count == 0`) ewaluuje do `false`, zbiór posiadający elementy do `true`.

4. **`string`**
   * Ograniczony obustronnie cudzysłowem, np. `"text"`.
   * Może zawierać dowolne znaki. Wspiera znaki ucieczki: `\n`, `\t`, `\"` oraz `\\`. Wystąpienie niezamkniętego cudzysłowu do końca linii kodu generuje błąd leksykalny.

5. **`File`**
   * Reprezentuje pojedynczy plik lub katalog w systemie.   
   
   * **Obiekt jest plikiem**
      * `.name` -> zwraca typ `string` (nazwa bazowa pliku, bez rozszerzenia, np. `"raport"`).
      * `.ext` -> zwraca typ `string` (rozszerzenie pliku wraz z kropką, np. `".pdf"`).
      * `.fullname` -> zwraca typ `string` (pełna nazwa pliku z rozszerzeniem, np. `"raport.pdf"`).
      * `.path` -> zwraca typ `string` (pełna, bezwzględna ścieżka dostępu do pliku).
      * `.size` -> zwraca typ `int` (rozmiar pliku w bajtach).
      * `.is_dir` -> zwraca typ `bool`, w tym wypadku będzie to wartość `false`

   * **Obiekt jest katalogiem**
      * `.name` -> zwraca typ `string` (nazwa katalogu, np. `"home"`).
      * `.ext` -> zwraca typ `string` (zawsze zwraca pusty ciąg znaków `""`).
      * `.fullname` -> zwraca typ `string` (zwraca dokładnie to samo co `.name`).
      * `.path` -> zwraca typ `string` (pełna, bezwzględna ścieżka dostępu do katalogu).
      * `.size` -> zwraca typ `int` (zawsze zwraca wartość `0`; w celu optymalizacji interpreter nie wylicza rekurencyjnie wagi całej zawartości folderu podczas skanowania).
      * `.is_dir` -> zwraca typ `bool`, w tym wypadku będzie to wartość `true`

6. **`Fileset`**
   * Reprezentuje kolekcję unikalnych obiektów typu `File`. 
   * Architektonicznie jest to nieuporządkowany zbiór (realizowany pod spodem jako *Hash Set*). Nie posiada indeksów numerycznych, a kolejność elementów zwracanych podczas iteracji w pętli `foreach` nie jest z góry gwarantowana ani deterministyczna.
   * Zbiór nie dopuszcza duplikatów. Interpreter ocenia tożsamość obiektów wyłącznie na podstawie ich właściwości `.path` (pełnej, bezwzględnej ścieżki w systemie). Próba dodania do zbioru obiektu o ścieżce, która już w nim istnieje, zostanie zignorowana bez zgłaszania błędu.
   * Posiada jeden atrybut tylko do odczytu `.count` zwracający typ `int` (aktualna ilość elementów w zbiorze).

#### 1.2. Deklaracja, Inicjalizacja i Mutowalność
* **Wymóg inicjalizacji:** Język nie dopuszcza deklaracji zmiennej bez jej natychmiastowej inicjalizacji. Zapobiega to błędom semantycznym związanym z użyciem niezainicjowanej pamięci.
    * *Poprawnie:* `int x = 5;`
    * *Niepoprawnie (Błąd składniowy):* `int x;`
* **Mutowalność:** Wszystkie zmienne w języku są w pełni mutowalne. Zmiennej można wielokrotnie przypisywać nową wartość, pod warunkiem zachowania zgodności typu.
    * *Przykład:* 
        ```
        int counter = 0;
        counter = counter + 1;      # Poprawne
        counter = "one";            # Błąd semantyczny - niezgodność typów
        ```

#### 1.3. Zasięg widoczności i przykrywanie zmiennych
* **Zasięg blokowy:** Czas życia i widoczność zmiennej są ograniczone do bloku kodu, w którym została zadeklarowana. Blok kodu wyznaczają nawiasy klamrowe `{ }`. Zmienne deklarowane poza jakimkolwiek blokiem są zmiennymi globalnymi całego skryptu.
    * *Przykład:*
        ```
        int x = 5;
        {
            int y = x - 2;              # Poprawne
        }
        y = 12;                         # Błąd semantyczny - użycie zmiennej poza blokiem kodu, w którym została zadeklarowana
        ```
* **Przykrywanie zmiennych:** Język pozwala na deklarację zmiennej o takiej samej nazwie w bloku wewnętrznym, jaka istnieje już w bloku zewnętrznym.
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

#### 1.4. Komentarze
Język obsługuje komentarze jednolinijkowe rozpoczynające się od znaku `#`. Analizator leksykalny całkowicie ignoruje wszystkie znaki znajdujące się po `#`, aż do napotkania znaku nowej linii, nie przekazując ich do analizatora składniowego.

#### 1.5. Identyfikatory i zasady nazewnictwa
Nazwy zmiennych oraz funkcji podlegają rygorystycznym regułom analizatora leksykalnego. Próba użycia nazwy niezgodnej z poniższymi zasadami skutkuje natychmiastowym błędem na etapie parsowania kodu:

* Identyfikator może składać się wyłącznie z małych i wielkich liter alfabetu angielskiego (`a-z`, `A-Z`), cyfr (`0-9`) oraz znaku podkreślenia (`_`).
* Identyfikator musi zaczynać się od litery. Rozpoczynanie nazwy od cyfry lub znaku podkreślenia jest zabronione.
* Maksymalna długość identyfikatora wynosi **255 znaków**.
* Język jest w pełni wrażliwy na wielkość liter. Zmienne `variable`, `Variable` oraz `VARIABLE` są traktowane przez interpreter jako trzy zupełnie niezależne identyfikatory.
* Identyfikator nie może być zarezerwowanym słowem kluczowym języka (np. `if`, `while`, `int`, `File`, `func`, `true`, `false`).
* Ponadto, wszystkie nazwy **funkcji wbudowanych** (np. `print`, `scan_dir`, `to_int`, `delete_files`) znajdują się w chronionej przestrzeni nazw. Próba zadeklarowania zmiennej lub funkcji o takiej samej nazwie zostanie zablokowana przez analizator semantyczny i wygeneruje błąd (Redefinition of built-in identifier).

---

### 2. Operatory i Tabela Konwersji Typów

Język definiuje z góry określone, dopuszczalne kombinacje typów dla operatorów wieloargumentowych. Każda próba użycia operatora dla kombinacji typów niewymienionej w poniższej tabeli skutkuje błędem semantycznym (np. próba dodania `File + int`).

#### 2.1. Tabela operatorów dwuargumentowych

| Lewy operand | Operator(y) | Prawy operand | Typ wynikowy | Opis działania |
| :--- | :---: | :--- | :--- | :--- |
| `int` | `+`, `-`, `*`, `/` | `int` | `int` | Standardowa arytmetyka całkowitoliczbowa. Dzielenie przez 0 rzuca błąd. |
| `float` | `+`, `-`, `*`, `/` | `float` | `float` | Arytmetyka zmiennoprzecinkowa. Dzielenie przez 0.0 rzuca błąd. |
| `int` | `+`, `-`, `*`, `/` | `float` | `float` | Niejawna promocja lewego operandu (`int`) do `float`. |
| `float` | `+`, `-`, `*`, `/` | `int` | `float` | Niejawna promocja prawego operandu (`int`) do `float`. |
| `int`, `float` | `<`, `>`, `<=`, `>=`, `==`, `!=` | `int`, `float` | `bool` | Porównanie wartości. Jeśli typy są mieszane, następuje promocja `int` do `float`. |
| `bool` | `&&`, `\|\|` | `bool` | `bool` | Koniunkcja (AND) i alternatywa (OR) logiczna. |
| `string` | `+` | `string` | `string` | Konkatenacja  dwóch ciągów znaków. |
| `string` | `==`, `!=` | `string` | `bool` | Sprawdzenie identyczności dwóch ciągów znaków. |
| `Fileset` | `==`, `!=` | `Fileset` | `bool` | Sprawdzenie identyczności dwóch zbiorów. Zwraca `true` dla `==` jeśli oba zbiory zawierają dokładnie te same obiekty, niezależnie od kolejności. |
| `Fileset` | `+` | `Fileset` | `Fileset` | Suma zbiorów (łączy dwie kolekcje obiektów, ignorując duplikaty). |
| `Fileset` | `-` | `Fileset` | `Fileset` | Różnica zbiorów (zwraca pliki z lewego zbioru, których nie ma w prawym). |
| `Fileset` | `+` | `File` | `Fileset` | Dodaje pojedynczy obiekt do zbioru (jeśli jeszcze w nim nie istnieje). |
| `File` | `+` | `Fileset` | `Fileset` | Dodaje pojedynczy obiekt do zbioru (przemienność operatora `+`). |
| `Fileset` | `-` | `File` | `Fileset` | Usuwa wskazany obiekt ze zbioru (jeśli w nim istnieje). |

#### 2.2. Operatory jednoargumentowe
* `-` (Negacja arytmetyczna): Dostępna dla typów `int` oraz `float`.
* `!` (Negacja logiczna): Dostępna dla typu `bool`. Zamienia `true` na `false` i odwrotnie.

#### 2.3. Rzutowanie Jawne
Język udostępnia zestaw wbudowanych funkcji dokonujących jawnej konwersji. Jeśli konwersja ze `string` na typ liczbowy się nie powiedzie (np. podano nieliczbowy ciąg znaków), interpreter zgłosi błąd czasu wykonania (Runtime Error).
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

### 3. Funkcje

Język pozwala na definiowanie własnych podprogramów w postaci funkcji. Ze względu na silne i statyczne typowanie, każda funkcja musi jawnie określać typy przyjmowanych argumentów oraz typ zwracanej wartości (lub typ `void`, jeśli nie zwraca żadnej wartości).

#### 3.1. Deklaracja i wywoływanie
Definicja funkcji rozpoczyna się od słowa kluczowego `func`, po którym następuje unikalna nazwa funkcji, lista parametrów w nawiasach okrągłych oraz typ zwracany poprzedzony znakiem strzałki `->`. Ciało funkcji znajduje się w nawiasach klamrowych. Funkcja niebędąca typu `void` musi zakończyć się instrukcją `return` zwracającą wartość zgodną z deklaracją.
* *Przykład:*
    ```
    func sum(int a, int b) -> int {
        int result = a + b;
        return result;
    }
    
    int calculations = sum(5, 10);
    ```

#### 3.2. Przekazywanie argumentów
Ze względu na optymalizację pamięci oraz bezpieczeństwo danych, język różnicuje sposób przekazywania argumentów do funkcji w zależności od ich typu:
* **Przekazywanie przez wartość:** Typy proste (`int`, `float`, `bool`, `string`) są zawsze kopiowane. Modyfikacja argumentu wewnątrz funkcji nie wpływa na zmienną oryginalną znajdującą się w zasięgu wywołującym.
* **Przekazywanie przez referencję:** Zmienne typu `Fileset` oraz `File` są przekazywane przez referencję. Kopiowany jest jedynie wskaźnik do kolekcji, co zapobiega kosztownemu kopiowaniu dużych zbiorów plików w pamięci. Zmodyfikowanie (np. dodanie lub usunięcie pliku) argumentu typu `Fileset` wewnątrz funkcji wpłynie na oryginalny zbiór.

#### 3.3. Rekurencja
Język wspiera rekurencję, pozwalając funkcji na wywoływanie samej siebie wewnątrz własnego bloku kodu. Aby jednak zabezpieczyć środowisko przed zawieszeniem się w nieskończonej pętli, interpreter posiada wbudowany limit maksymalnej głębokości rekurencji (domyślnie 1000 zagnieżdżonych wywołań). 
Próba przekroczenia tego limitu skutkuje natychmiastowym przerwaniem działania skryptu i zgłoszeniem błędu czasu wykonania (Recursion Depth Exceeded).

#### 3.4. Przeciążanie i parametry domyślne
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

### 4. Funkcje Wbudowane

Język dostarcza zestaw wbudowanych funkcji zaimplementowanych bezpośrednio w interpreterze, które umożliwiają interakcję z systemem operacyjnym oraz zarządzanie plikami. Próba wywołania tych funkcji z niepoprawną ścieżką lub brakiem uprawnień systemu operacyjnego skutkuje błędem czasu wykonania (Runtime Error).

#### 4.1. Operacje wejścia/wyjścia

* `print(string message) -> void`
    * Wypisuje podany ciąg znaków na standardowe wyjście (konsolę), dodając na końcu znak nowej linii.
* `input(string prompt = "") -> string`
    * Zatrzymuje wykonywanie skryptu i oczekuje na wprowadzenie tekstu przez użytkownika ze standardowego wejścia (aż do wciśnięcia klawisza Enter). 
    * Opcjonalny parametr `prompt` pozwala na wyświetlenie ciągu znaków (np. `"Podaj ścieżkę: "`) przed oczekiwaniem na wpis.
    * Funkcja zawsze zwraca wprowadzony ciąg znaków jako `string`. Aby wczytać liczbę, programista musi użyć jawnego rzutowania, np.: `int limit = to_int(input("Podaj limit plików: "));`

#### 4.2. Skanowanie i Zarządzanie Zbiorem

* `scan_dir(string path, int max_depth = 0) -> Fileset`
    * Skanuje katalog pod podaną ścieżką `path` i zwraca obiekt `Fileset` zawierający reprezentację znalezionych w nim plików.
    * Parametr opcjonalny `max_depth` określa maksymalną głębokość przeszukiwania podkatalogów:
        * `0` (domyślnie): skanuje wyłącznie pliki bezpośrednio w podanej ścieżce (bez wchodzenia do podkatalogów).
        * `> 0`: określa ile poziomów podkatalogów funkcja ma przeszukać (np. `1` oznacza wejście tylko jeden poziom w dół).
        * `-1`: oznacza brak limitu głębokości (pełne, rekursywne przeszukanie całego drzewa katalogów).
* `filter_dirs(Fileset target_set) -> Fileset`
    * Zwraca nowy zbiór zawierający wyłącznie te obiekty ze zbioru źródłowego, które są katalogami (`.is_dir == true`).
* `filter_by_name(Fileset target_set, string phrase) -> Fileset`
    * Przyjmuje istniejący zbiór plików i zwraca nowy zbiór zawierający tylko te obiekty, których nazwa bazowa (`.name`) zawiera podaną frazę `phrase`.
* `filter_by_ext(Fileset target_set, string extension) -> Fileset`
    * Zwraca nowy zbiór zawierający wyłącznie obiekty, których rozszerzenie (`.ext`) jest dokładnie równe podanemu ciągowi znaków (np. `".pdf"`). Jeśli zbiór zawiera foldery (które nie mają rozszerzeń), zostaną one automatycznie odfiltrowane.
* `filter_by_size(Fileset target_set, int min_bytes, int max_bytes = -1) -> Fileset`
    * Zwraca zbiór plików, których rozmiar w bajtach jest większy bądź równy `min_bytes`. Jeśli podano `max_bytes` (wartość różna od `-1`), rozmiar musi być również mniejszy bądź równy tej wartości.

#### 4.3. Fizyczne operacje na plikach i katalogach

* `copy_files(Fileset target_set, string destination_path) -> bool`
    * Kopiuje wszystkie obiekty ze zbioru `target_set` do fizycznego folderu wskazanego w `destination_path`. Jeśli w zbiorze znajduje się katalog, jest on kopiowany rekurencyjnie (wraz z całą swoją zawartością). Jeśli folder docelowy nie istnieje, zostanie utworzony. Zwraca `true` w przypadku pełnego sukcesu, lub rzuca błędem, jeśli operacja się nie powiedzie.
* `move_files(Fileset target_set, string destination_path) -> bool`
    * Działa analogicznie do `copy_files`, ale po udanym skopiowaniu fizycznie usuwa oryginalne obiekty z ich źródłowych lokalizacji.
* `delete_files(Fileset target_set) -> bool`
    * Bezpowrotnie usuwa z dysku wszystkie obiekty wchodzące w skład podanego zbioru `target_set`. W przypadku, gdy obiektem jest katalog, usuwany jest on rekurencyjnie wraz z całą zawartością.
* `create_dir(string path) -> bool`
    * Tworzy nowy, pusty folder pod wskazaną ścieżką `path`. Jeśli ścieżka zawiera nieistniejące katalogi nadrzędne, zostaną one również utworzone (odpowiednik `mkdir -p` w systemach Unix). Zwraca `true` przy sukcesie.
* `delete_dir(string path) -> bool`
    * Bezpowrotnie usuwa folder pod wskazaną ścieżką wraz z całą jego zawartością. Stanowi wygodną alternatywę dla `delete_files`, gdy chcemy usunąć konkretny katalog bez konieczności wcześniejszego skanowania go do obiektu `Fileset`.

---

### 5. Instrukcje Sterujące

#### 5.1. Instrukcja warunkowa `if`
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

#### 5.2. Pętla `while`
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

#### 5.3. Pętla `foreach`
Dedykowana, bezpieczna pętla do iterowania po obiektach wewnątrz typu `Fileset`. Pętla gwarantuje, że typem pojedynczego elementu wyciąganego ze zbioru jest zawsze obiekt `File` (tylko do odczytu).
* *Przykład:*
    ```
    Fileset images = scan_dir("/home/user/Pictures");
    
    foreach (File img in images) {
        print("Przetwarzam obraz: " + img.fullname);
        print("Rozmiar: " + to_string(img.size) + " bajtów");
    }
    ```

#### 5.4. Instrukcje skoku (`break`, `continue`)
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

#### 5.5. Blok `try/catch`
Mechanizm pozwalający na przechwytywanie i obsługę błędów czasu wykonania (Runtime Errors) bez przerywania działania całego skryptu. 
* Jeśli wewnątrz bloku `try` wystąpi błąd (np. brak uprawnień do pliku lub dzielenie przez zero), wykonywanie tego bloku jest natychmiast przerywane, a sterowanie przechodzi do bloku `catch`. 
* Blok `catch` wymaga zadeklarowania lokalnej zmiennej typu `string` (np. `catch (string err)`), do której interpreter automatycznie wstrzyknie treść komunikatu o błędzie. Zmienna ta jest widoczna tylko wewnątrz bloku `catch`.
* Mechanizm `try/catch` przechwytuje **wyłącznie** błędy czasu wykonania. Błędy leksykalne, składniowe i semantyczne zawsze przerywają kompilację.

* *Przykład*
    ```
    Fileset old_configs = scan_dir("/etc/app/config");

    try {
        print("Usuwanie starych konfiguracji...");
        delete_files(old_configs);
        print("Pliki zostały pomyślnie usunięte");
    } catch (string err_msg) {
        print("Operacja nie powiodła się, szczegóły błędu: " + err_msg);
    }

    # Dalszy kod programu

    ```

---

### 6. Obsługa Błędów

Proces analizy i wykonywania skryptu w języku został podzielony na fazy. Język stosuje strategię **akumulacji błędów** na etapach przed uruchomieniem programu, co pozwala na zwrócenie programiście listy kilku usterek w jednym przebiegu analizatora.

* **Fazy analizy (Leksykalna, Składniowa, Semantyczna):** W przypadku napotkania błędu na tych etapach, interpreter loguje go, pomija kod do najbliższego bezpiecznego tokenu, np. klamry lub średnika i kontynuuje sprawdzanie reszty pliku. Aby uniknąć kaskadowego zalewu fałszywych błędów wynikających z jednej usterki, interpreter przerywa analizę po napotkaniu **10 błędów**. Skrypt, w którym wykryto choć jeden błąd w tych fazach, nie przejdzie do fazy wykonania.
* **Faza wykonania:** Podczas fizycznego wykonywania skryptu każdy nieobsłużony przez blok `try catch` błąd natychmiastowo i bezwarunkowo przerywa działanie programu, aby uniknąć nieprzewidywalnego zachowania systemu plików.

Komunikaty o błędach zgłaszane przez interpreter na standardowe wyjście (stderr) są ustandaryzowane i zawsze wskazują dokładną lokalizację problemu.

#### 6.1. Błędy Leksykalne
Wykrywane przez Lexer, gdy ciąg znaków nie pasuje do żadnego zdefiniowanego tokenu.
* *Przykład błędu:* Niezamknięty cudzysłów.
* *Przykładowy komunikat:* `[Lexical Error] Line 12, Column 15: Unclosed string literal.`

#### 6.2. Błędy Składniowe
Wykrywane przez Parser, gdy ułożenie tokenów narusza gramatykę EBNF języka.
* *Przykład błędu:* Brakujący nawias zamykający w instrukcji `if`.
* *Przykładowy komunikat:* `[Syntax Error] Line 4, Column 30: Expected ')', but found '{'.`

#### 6.3. Błędy Semantyczne
Wykrywane podczas budowania i analizy drzewa składniowego (AST). Składnia jest poprawna, ale kod narusza zasady logiki języka.
* *Przykłady błędów:* Niezgodność typów w operacji dodawania, użycie niezadeklarowanej zmiennej, czy próba użycia instrukcji `break` poza pętlą.
* *Przykładowe komunikaty:*
  `[Semantic Error] Line 22, Column 5: Type mismatch. Cannot apply operator '+' to types 'Fileset' and 'int'.`
  `[Semantic Error] Line 8, Column 1: Redefinition of built-in identifier 'print'.`
  `[Semantic Error] Line 30, Column 9: 'break' statement must be inside a loop.`

#### 6.4. Błędy Czasu Wykonania (Runtime Errors)
Wykrywane w trakcie ewaluacji poprawnie skompilowanego drzewa AST. Są to jedyne błędy, które mogą zostać przechwycone przez instrukcję `try/catch`. Jeśli wystąpią poza blokiem `try`, przerywają działanie programu.
* *Przykłady błędów:* Dzielenie przez zero, brak uprawnień do modyfikacji pliku, nieudane rzutowanie tekstowe.
* *Przykładowe komunikaty:*
  `[Runtime Error] Line 45: Division by zero.`
  `[Runtime Error] Line 19: Operation failed. Insufficient permissions to delete directory '/root/config'.`
  `[Runtime Error] Line 52: Invalid cast. Cannot convert string "abc" to int.`

