### 1. Szczegółowa Semantyka Języka: Typy danych i Zmienne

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
   * Przyjmuje wyłącznie wartości `true` lub `false`. Wykorzystywana jako warunek w instrukcjach sterujących (`if`, `while`). 
   * **Rzutowanie niejawne:** Dla wygody programisty język dopuszcza niejawne rzutowanie typów liczbowych (`int`, `float`) na `bool` wewnątrz warunków instrukcji `if` oraz `while`. Wartość `0` (lub `0.0`) ewaluuje do `false`, a każda inna do `true`.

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



