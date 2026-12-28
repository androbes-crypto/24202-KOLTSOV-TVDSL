# Отчёт по HW6. Логика Хоара и слабые предусловия

## 1. Правила вычисления `wp` и схема доказательства

Для императивного языка **Funny** (целочисленные переменные, присваивание, последовательная композиция, условный оператор `if/else`, цикл `while` с аннотацией `invariant`) используются стандартные правила трансформатора предикатов Дейкстры ($wp$):

1. **Пустой оператор:**
   $$wp(\texttt{skip},\; Q) \equiv Q$$
2. **Присваивание:**
   $$wp(x := E,\; Q) \equiv Q[x \mapsto E]$$
3. **Последовательная композиция:**
   $$wp(S_1;\; S_2,\; Q) \equiv wp(S_1,\; wp(S_2,\; Q))$$
4. **Ветвление:**
   $$wp(\texttt{if } B \texttt{ then } S_1 \texttt{ else } S_2,\; Q) \equiv (B \to wp(S_1, Q)) \land (\neg B \to wp(S_2, Q))$$
5. **Цикл `while B invariant I { S }` (генерация условий верификации VC):**
   Для доказательства тройки Хоара $\{P\}\; \text{init};\; \texttt{while } B \texttt{ invariant } I\ \{ S \};\; \text{after}\; \{Q\}$ достаточно доказать три условия верификации (Verification Conditions):
   * **VC1 (Инициализация):** $P \to wp(\text{init},\; I)$
   * **VC2 (Сохранение инварианта):** $(I \land B) \to wp(S,\; I)$
   * **VC3 (Выход из цикла):** $(I \land \neg B) \to wp(\text{after},\; Q)$
6. **Завершение цикла (эскиз полной корректности):**
   Задаётся вариантная функция $V$ со значениями в $\mathbb{Z}$ такая, что:
   * $(I \land B) \to (V \ge 0)$ — ограниченность снизу;
   * $\{I \land B \land V = v_0\}\; S\; \{V < v_0\}$ — строгое убывание на каждой итерации.

---

## 2. Формальные спецификации, вычисление `wp` и доказательства

### 2.1. `clamp` — ограничение числа интервалом

Исходный файл: [`funny/clamp.funny`](funny/clamp.funny).

```funny
clamp(x: int, lo: int, hi: int) returns (res: int)
    requires lo <= hi
    ensures  lo <= res and res <= hi
             and (x < lo -> res == lo)
             and (x > hi -> res == hi)
             and (lo <= x and x <= hi -> res == x)
{
    if (x < lo) {
        res = lo;
    } else {
        if (x > hi) {
            res = hi;
        } else {
            res = x;
        }
    }
}
```

#### Спецификация
* Предусловие: $P \equiv (lo \le hi)$.
* Постусловие:
  $$Q(res) \equiv (lo \le res \le hi) \land (x < lo \to res = lo) \land (x > hi \to res = hi) \land (lo \le x \le hi \to res = x)$$

#### Вычисление `wp`
1. Для внутреннего ветвления $S_{\text{inner}} \equiv \texttt{if } (x > hi)\ \{ res = hi; \}\ \texttt{else}\ \{ res = x; \}$:
   $$wp(S_{\text{inner}},\; Q) \equiv (x > hi \to Q(hi)) \land (x \le hi \to Q(x))$$
2. Для всего тела $S$:
   $$wp(S,\; Q) \equiv (x < lo \to Q(lo)) \land \bigl(x \ge lo \to \bigl((x > hi \to Q(hi)) \land (x \le hi \to Q(x))\bigr)\bigr)$$

#### Доказательство $P \to wp(S, Q)$
Пусть выполнено $P$: $lo \le hi$. Разберём три взаимоисключающих случая:

1. **$x < lo$:** требуется доказать $Q(lo)$.
   * $lo \le lo \le hi$ — верно из $P$.
   * $x < lo \to lo = lo$ — верно.
   * $x > hi \to lo = hi$ — посылка $x > hi$ ложна, так как $x < lo \le hi \implies x < hi$.
   * $lo \le x \le hi \to lo = x$ — посылка ложна, так как $x < lo$.
2. **$x \ge lo \land x > hi$:** требуется доказать $Q(hi)$.
   * $lo \le hi \le hi$ — верно из $P$.
   * $x < lo \to hi = lo$ — посылка ложна ($x \ge lo$).
   * $x > hi \to hi = hi$ — верно.
   * $lo \le x \le hi \to hi = x$ — посылка ложна ($x > hi$).
3. **$x \ge lo \land x \le hi$:** требуется доказать $Q(x)$.
   * $lo \le x \le hi$ — верно по условию случая.
   * $x < lo \to x = lo$ и $x > hi \to x = hi$ — посылки ложны.
   * $lo \le x \le hi \to x = x$ — верно.

**Завершение:** циклов и рекурсии нет, процедура завершается за $O(1)$ шагов.

---

### 2.2. `int_div` — целочисленное деление с остатком

Исходный файл: [`funny/int_div.funny`](funny/int_div.funny).

```funny
int_div(a: int, b: int) returns (q: int, r: int)
    requires a >= 0 and b > 0
    ensures  a == q * b + r and 0 <= r and r < b
{
    q = 0;
    r = a;
    while (r >= b)
        invariant (a == q * b + r and r >= 0 and b > 0)
    {
        r = r - b;
        q = q + 1;
    }
}
```

#### Спецификация
* $P \equiv (a \ge 0 \land b > 0)$
* $Q \equiv (a = q \cdot b + r \land 0 \le r < b)$
* $I \equiv (a = q \cdot b + r \land r \ge 0 \land b > 0)$
* $B \equiv (r \ge b)$

#### Вычисление `wp` и доказательство VC
1. **VC1 (Инициализация):** $\text{init} \equiv (q := 0;\; r := a)$.
   $$wp(r := a,\; I) \equiv (a = q \cdot b + a \land a \ge 0 \land b > 0)$$
   $$wp(\text{init},\; I) \equiv (a = 0 \cdot b + a \land a \ge 0 \land b > 0) \equiv (a \ge 0 \land b > 0)$$
   Импликация $P \to wp(\text{init}, I)$ является тавтологией.

2. **VC2 (Сохранение инварианта):** $S_{\text{body}} \equiv (r := r - b;\; q := q + 1)$.
   $$wp(q := q + 1,\; I) \equiv (a = (q + 1) \cdot b + r \land r \ge 0 \land b > 0)$$
   $$wp(S_{\text{body}},\; I) \equiv (a = (q + 1) \cdot b + (r - b) \land r - b \ge 0 \land b > 0)$$
   Упрощая $(q + 1) \cdot b + (r - b) = q \cdot b + b + r - b = q \cdot b + r$, получаем:
   $$wp(S_{\text{body}},\; I) \equiv (a = q \cdot b + r \land r \ge b \land b > 0)$$
   Из $I \land B$ следуют все три конъюнкта ($a = q \cdot b + r$ и $b > 0$ из $I$, $r \ge b$ из $B$). Импликация $(I \land B) \to wp(S_{\text{body}}, I)$ доказана.

3. **VC3 (Выход из цикла):** $\text{after} \equiv \texttt{skip}$.
   $$I \land \neg B \equiv (a = q \cdot b + r \land r \ge 0 \land b > 0 \land r < b)$$
   Отсюда напрямую следует $a = q \cdot b + r \land 0 \le r < b$, то есть $Q$.

#### Эскиз завершения
Вариантная функция $V = r$:
* При $I \land B$ имеем $r \ge 0 \implies V \ge 0$.
* Если до итерации $V = r_0$, то после выполнения $r := r - b$ новое значение $V' = r_0 - b < r_0$ (так как $b > 0$ из $I$).
* Целочисленная $V$ ограничена снизу нулём и строго убывает $\implies$ цикл завершается за $\lfloor a/b \rfloor$ итераций.

---

### 2.3. `fast_pow` — быстрое возведение в степень

Исходный файл: [`funny/fast_pow.funny`](funny/fast_pow.funny).  
*(Функция `pow(x, k)` обозначает математическую степень $x^k$ с соглашением $x^0 = 1$; оператор `/` — целочисленное деление $\lfloor \cdot / 2 \rfloor$.)*

```funny
fast_pow(x: int, n: int) returns (res: int)
    requires n >= 0
    ensures  res == pow(x, n)
uses base: int, exp: int
{
    res = 1;
    base = x;
    exp = n;
    while (exp > 0)
        invariant (exp >= 0 and res * pow(base, exp) == pow(x, n))
    {
        if (exp % 2 == 1) {
            res = res * base;
        } else {
            skip;
        }
        base = base * base;
        exp = exp / 2;
    }
}
```

#### Спецификация
* $P \equiv (n \ge 0)$
* $Q \equiv (res = x^n)$
* $I \equiv (exp \ge 0 \land res \cdot base^{exp} = x^n)$
* $B \equiv (exp > 0)$

#### Вычисление `wp` и доказательство VC
1. **VC1 (Инициализация):** $\text{init} \equiv (res := 1;\; base := x;\; exp := n)$. Подставляем с конца:
   $$wp(\text{init},\; I) \equiv (n \ge 0 \land 1 \cdot x^{n} = x^n) \equiv (n \ge 0)$$
   Это в точности $P$, значит $P \to wp(\text{init}, I)$ верно.

2. **VC2 (Сохранение инварианта):** тело $S_{\text{body}} \equiv (\texttt{if } exp \bmod 2 = 1 \texttt{ then } res := res \cdot base \texttt{ else skip};\; base := base \cdot base;\; exp := exp / 2)$.
   Считаем с конца:
   $$wp(exp := exp/2,\; I) \equiv (exp/2 \ge 0 \land res \cdot base^{exp/2} = x^n)$$
   $$wp(base := base \cdot base,\; \ldots) \equiv (exp/2 \ge 0 \land res \cdot (base^2)^{exp/2} = x^n) =: R$$
   Для ветвления:
   $$wp(\text{if}, R) \equiv (exp \bmod 2 = 1 \to R[res \mapsto res \cdot base]) \land (exp \bmod 2 \ne 1 \to R)$$
   Пусть выполнено $I \land B$, то есть $exp > 0$ и $res \cdot base^{exp} = x^n$. Тогда $exp/2 \ge 0$. Два случая:
   * $exp = 2k + 1$ (нечётное): $res \cdot base \cdot (base^2)^{k} = res \cdot base^{2k+1} = res \cdot base^{exp} = x^n$.
   * $exp = 2k$ (чётное): $res \cdot (base^2)^{k} = res \cdot base^{2k} = res \cdot base^{exp} = x^n$.

   В обоих случаях $R$ (с нужной подстановкой) верно, значит $(I \land B) \to wp(S_{\text{body}}, I)$ доказано.

3. **VC3 (Выход из цикла):** $I \land \neg B$ даёт $exp \ge 0 \land exp \le 0$, то есть $exp = 0$. Тогда $res \cdot base^0 = res = x^n$, что и есть $Q$.

#### Эскиз завершения
Вариант $V = exp$:
* При $I \land B$: $exp \ge 0$, значит $V \ge 0$.
* Если $exp = e_0 > 0$, то после $exp := e_0 / 2$ получаем $V' = \lfloor e_0/2 \rfloor < e_0$.
* $V$ целая, неотрицательная и строго убывает, значит цикл делает не больше $\lfloor \log_2 n \rfloor + 1$ итераций.

---

### 2.4. `gcd` — алгоритм Евклида вычитанием

Исходный файл: [`funny/gcd.funny`](funny/gcd.funny).  
*(`gcd_math(a, b)` — математический НОД. Используем два его свойства: $gcd(x, x) = x$ и $gcd(x - y, y) = gcd(x, y)$.)*

```funny
gcd(a: int, b: int) returns (res: int)
    requires a > 0 and b > 0
    ensures  res == gcd_math(a, b)
uses x: int, y: int
{
    x = a;
    y = b;
    while (x != y)
        invariant (x > 0 and y > 0 and gcd_math(x, y) == gcd_math(a, b))
    {
        if (x > y) {
            x = x - y;
        } else {
            y = y - x;
        }
    }
    res = x;
}
```

#### Спецификация
* $P \equiv (a > 0 \land b > 0)$
* $Q \equiv (res = gcd(a, b))$
* $I \equiv (x > 0 \land y > 0 \land gcd(x, y) = gcd(a, b))$
* $B \equiv (x \ne y)$

#### Вычисление `wp` и доказательство VC
1. **VC1 (Инициализация):** $\text{init} \equiv (x := a;\; y := b)$.
   $$wp(\text{init},\; I) \equiv (a > 0 \land b > 0 \land gcd(a, b) = gcd(a, b))$$
   Следует из $P$.

2. **VC2 (Сохранение инварианта):**
   $$wp(\text{if } x > y \ldots,\; I) \equiv (x > y \to (x - y > 0 \land y > 0 \land gcd(x - y, y) = gcd(a, b))) \land (x \le y \to (x > 0 \land y - x > 0 \land gcd(x, y - x) = gcd(a, b)))$$
   Пусть выполнено $I \land B$.
   * Если $x > y$: $x - y > 0$ по условию ветки, $y > 0$ из $I$, а $gcd(x - y, y) = gcd(x, y) = gcd(a, b)$.
   * Если $x \le y$, то из $x \ne y$ получаем $x < y$, значит $y - x > 0$; $x > 0$ из $I$, и $gcd(x, y - x) = gcd(x, y) = gcd(a, b)$.

3. **VC3 (Выход из цикла):** $\text{after} \equiv (res := x)$, $wp(\text{after}, Q) \equiv (x = gcd(a, b))$.
   Из $I \land \neg B$ имеем $x = y$, поэтому $gcd(x, y) = gcd(x, x) = x$, и $x = gcd(a, b)$.

#### Эскиз завершения
Вариант $V = x + y$:
* При $I$ оба числа положительны, значит $V > 0$.
* В ветке $x > y$ значение $V$ уменьшается на $y > 0$, в другой ветке — на $x > 0$.
* $V$ целая, ограничена снизу и строго убывает, значит цикл завершается.

---

## 3. Где были сложности

* **Инвариант для `fast_pow`.** Сначала пытался записать инвариант только через `res` и `exp`, но он не держится, пока `base` меняется. Помогло добавить `base` и связать всё равенством $res \cdot base^{exp} = x^n$.
* **Нечётный и чётный `exp`.** Подстановка при вычислении wp для `if` внутри цикла получается громоздкой, поэтому доказательство разбито на случаи $exp = 2k+1$ и $exp = 2k$.
* **Инвариант для `int_div`.** Нужно было не забыть $r \ge 0$ и $b > 0$ в самом инварианте: без них нельзя показать $Q$ на выходе и убывание варианта.
* **Ветвления в `clamp`.** Постусловие состоит из нескольких импликаций, поэтому проверка разбита на три случая, и в каждом нужно показать, что ложные посылки действительно ложны.
* **`gcd`.** В ветке `else` нужно заметить, что из $x \ne y$ и $x \le y$ следует $x < y$, иначе не получается $y - x > 0$.

## 4. Связь с проектом (VC-генератор)

* $wp$ для `skip`, присваивания, последовательности и `if/else` считается рекурсивно по AST: для присваивания подставляем выражение в постусловие, для `if` строим конъюнкцию двух импликаций.
* Для `while` берётся инвариант из аннотации (если его нет, то `true`) и порождаются три условия: VC1 (до цикла), VC2 (тело) и VC3 (после цикла). Тело и хвост после цикла обрабатываются теми же правилами.
* Каждое VC записывается как формула, и проверяется её отрицание в SMT-решателе: `unsat` значит, что условие доказано.
* Разобранные здесь четыре процедуры можно использовать как тесты для генератора: он должен выдать условия, эквивалентные выведенным вручную.
