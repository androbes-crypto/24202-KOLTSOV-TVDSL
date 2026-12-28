# Демонстрация на защите

## 1. Путь одной программы

```bash
f=tests/examples/step05/good_while_basic.funny
python3 -m funnyc tokens "$f"
python3 -m funnyc ast "$f"
python3 -m funnyc check "$f" --types
python3 -m funnyc ir "$f" --cfg
python3 -m funnyc run "$f" sum 4
javap -c -s -cp build/out good_while_basic
```

Входной параметр n и результат r объявлены в заголовке. Для i тип выводится из присваивания 0. В CFG видны проверка i < n и обратное ребро из тела цикла. На JVM сумма 0 + 1 + 2 + 3 даёт 6. В javap покажи iadd, goto_w и ireturn.

## 2. Почему оптимизация корректна

```bash
python3 -m funnyc ir tests/demo.funny | sed -n '/^function folded/,/^function guard/p'
python3 -m funnyc run tests/demo.funny deaddiv 0
python3 -m funnyc run tests/demo.funny deaddiv 0 --no-opt
```

В folded остаётся return 16. В deaddiv оба вызова дают EXC ArithmeticException. Удаление присваивания с потенциальным исключением меняет поведение программы.

## 3. Копирование и несколько результатов

```bash
python3 -m funnyc run tests/demo.funny both '[1,2,3]'
python3 -m funnyc run tests/demo.funny divmod 17 5
python3 -m funnyc run tests/external/reverse.funny main '[1,2,3,4]' 4
python3 -m funnyc run tests/external/sqrt.funny main 17
```

Ожидаются (1,42), (3,2), [4,3,2,1] и 4. Ссылка на исходный массив остаётся прежней. Обновление создаёт новую копию. Несколько чисел передаются через отдельный int[].

## 4. Ошибка и её причина

```bash
python3 -m funnyc check tests/examples/step06/bad_modify_param_array.funny
python3 -m funnyc check tests/examples/step05/good_while_nested.funny
python3 -m funnyc run tests/demo.funny countdown 5
```

Обе диагностики говорят о попытке записи в параметр. В рабочей версии меняется локальная переменная, результат равен 5.
