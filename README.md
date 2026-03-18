### 1. Typy danych i Zmienne

Język charakteryzuje się statycznym i silnym typowaniem - każda zmienna w momencie deklaracji musi mieć jawnie określony typ, a interpreter rygorystycznie pilnuje zgodności typów podczas przypisywania i wykonywania operacji (jednak w celu zapewnienia większej elastyczności i zwiększenia wygody użytkownika zdefiniowana została zamknięta lista dozwolonych, niejawnych konwersji).

#### 1.1. Wbudowane typy danych

Język operuje na 6 podstawowych typach danych:

1. **`int`** 
   * Reprezentuje 64-bitową liczbę całkowitą ze znakiem (zakres od -9 223 372 036 854 775 808 do 9 223 372 036 854 775 807). 
   * Próba przypisania wartości przekraczającej ten zakres lub wynik operacji arytmetycznej przekraczający ten zakres skutkuje zgłoszeniem błędu semantycznego (Overflow) i przerwaniem wykonywania programu.

2. **`float`** 
   * Reprezentuje 64-bitową liczbę zmiennoprzecinkową podwójnej precyzji (zgodnie ze standardem IEEE 754, zakres od ok. ±2.23e-308 do ±1.80e+308). 
   * **Rzutowanie niejawne:** Język dopuszcza bezpieczną promocję typu `int` na `float` w wyrażeniach arytmetycznych (np. dodanie `int + float` zwróci `float`).

3. **`bool`** 
   * Przyjmuje wyłącznie wartości `true` lub `false`.
   * **Rzutowanie niejawne:** Dla wygody programisty język dopuszcza niejawne rzutowanie (koercję) wewnątrz warunków instrukcji `if` oraz `while`:
      * Typy liczbowe (`int`, `float`) - wartość `0` (lub `0.0`) ewaluuje do `false`, każda inna do `true`.
      * Typ `string` - pusty ciąg znaków `""` ewaluuje do `false`, każdy inny do `true`.
      * Typ `fileset` - pusty zbiór (`.count == 0`) ewaluuje do `false`, zbiór posiadający elementy do `true`.

4. **`string`**
   * Ograniczony obustronnie cudzysłowem, np. `"text"`.
   * Może zawierać dowolne znaki. Wspiera znaki ucieczki: `\n`, `\t`, `\"` oraz `\\`. Wystąpienie niezamkniętego cudzysłowu do końca linii kodu generuje błąd leksykalny.

5. **`file`**
   * Reprezentuje pojedynczy plik w systemie. Posiada właściwości tylko do odczytu:
      * `.name` -> zwraca typ `string` (sama nazwa bazowa pliku, bez rozszerzenia).
      * `.ext` -> zwraca typ `string` (samo rozszerzenie pliku wraz z kropką, np. `".pdf"`).
      * `.fullname` -> zwraca typ `string` (pełna nazwa pliku z rozszerzeniem, np. `"raport.pdf"`).
      * `.path` -> zwraca typ `string` (pełna, bezwzględna ścieżka dostępu do pliku w systemie operacyjnym).
      * `.size` -> zwraca typ `int` (rozmiar w bajtach).

6. **`fileset`**
   * Reprezentuje kolekcję unikalnych obiektów typu `file` (nie dopuszcza duplikatów).
   * Posiada atrybut tylko do odczytu `.count` zwracający typ `int` (ilość plików w zbiorze).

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
Język obsługuje komentarze jednolinijkowe rozpoczynające się od znaku `#`. Analizator leksykalny całkowicie ignoruje wszystkie znaki znajdujące się po `#`, aż do napotkania znaku nowej linii, nie przekazując ich do analizatora składniowego


### 2. Operatory i Tabela Konwersji Typów

Język definiuje z góry określone, dopuszczalne kombinacje typów dla operatorów wieloargumentowych. Każda próba użycia operatora dla kombinacji typów niewymienionej w poniższej tabeli skutkuje błędem semantycznym (np. próba dodania `file + int`)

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
| `fileset` | `+` | `fileset` | `fileset` | Suma zbiorów (łączy dwie kolekcje plików, ignorując duplikaty). |
| `fileset` | `-` | `fileset` | `fileset` | Różnica zbiorów (zwraca pliki z lewego zbioru, których nie ma w prawym). |
| `fileset` | `+` | `file` | `fileset` | Dodaje pojedynczy plik do zbioru (jeśli jeszcze w nim nie istnieje). |
| `file` | `+` | `fileset` | `fileset` | Dodaje pojedynczy plik do zbioru (przemienność operatora `+`). |
| `fileset` | `-` | `file` | `fileset` | Usuwa wskazany plik ze zbioru (jeśli w nim istnieje). |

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
    * `int` na `float` (dodaje część ułamkową `.0`, co jest kluczowe np. do wymuszenia precyzyjnego dzielenia zmiennoprzecinkowego na zmiennych całkowitoliczbowych).
* `to_bool(argument)` – konwertuje:
    * `int` oraz `float` na `bool` (wartości `0` i `0.0` ewaluują do `false`, każda inna wartość do `true`).
    * `string` na `bool` (pusty ciąg znaków `""` to `false`, każdy inny tekst to `true`).
    * `fileset` na `bool` (pusty zbiór plików, czyli `.count == 0`, to `false`, zbiór zawierający minimum jeden plik to `true`).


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
* **Przekazywanie przez wartość (Kopia):** Typy proste (`int`, `float`, `bool`, `string`) są zawsze kopiowane. Modyfikacja argumentu wewnątrz funkcji nie wpływa na zmienną oryginalną znajdującą się w zasięgu wywołującym.
* **Przekazywanie przez referencję:** Zmienne typu `fileset` oraz `file` są przekazywane przez referencję. Kopiowany jest jedynie wskaźnik do kolekcji, co zapobiega kosztownemu kopiowaniu dużych zbiorów plików w pamięci. Zmodyfikowanie (np. dodanie lub usunięcie pliku) argumentu typu `fileset` wewnątrz funkcji wpłynie na oryginalny zbiór.

### 3.3. Rekurencja
Język wspiera rekurencję, pozwalając funkcji na wywoływanie samej siebie wewnątrz własnego bloku kodu. Aby jednak zabezpieczyć środowisko przed zawieszeniem się w nieskończonej pętli, interpreter posiada wbudowany limit maksymalnej głębokości rekurencji (domyślnie 1000 zagnieżdżonych wywołań). 
Próba przekroczenia tego limitu skutkuje natychmiastowym przerwaniem działania skryptu i zgłoszeniem błędu czasu wykonania (Recursion Depth Exceeded).

#### 3.4. Brak przeciążania i parametry domyślne
Język **nie** wspiera przeciążania funkcji. W danym skrypcie nazwa funkcji musi być unikalna. Analizator semantyczny potraktuje próbę stworzenia dwóch funkcji o tej samej nazwie jako błąd.

Aby jednak zrekompensować ten brak i zapewnić elastyczność, język obsługuje **argumenty opcjonalne z wartościami domyślnymi**.
* Parametry opcjonalne muszą znajdować się na samym końcu listy argumentów w definicji funkcji. 
* Jeśli podczas wywołania funkcji programista pominie argument opcjonalny, interpreter automatycznie podstawi jego domyślną wartość.
* *Przykład:*
    ```
    func scan(string path, bool count_hidden_files = false) -> fileset {
        # Ciało funkcji
    }
    
    # Poprawne wywołania tej samej funkcji:
    fileset f1 = scan("C:/");         # Użyje count_hidden_files = false
    fileset f2 = scan("D:/", true);   # Jawnie nadpisze wartość na true
    ```


