import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.util.Arrays;

public final class Run {
    static Object parse(String arg, Class<?> type) {
        if (type == int.class) {
            return Integer.valueOf(arg);
        }
        if (!arg.startsWith("[") || !arg.endsWith("]")) {
            throw new IllegalArgumentException("Expected an array");
        }
        String text = arg.substring(1, arg.length() - 1).trim();
        if (text.isEmpty()) {
            return ImmutableIntArray.of();
        }
        return ImmutableIntArray.of(Arrays.stream(text.split(",", -1))
                .map(String::trim).mapToInt(Integer::parseInt).toArray());
    }

    public static void main(String[] args) throws ReflectiveOperationException {
        Class<?> module = Class.forName(args[0]);
        for (Method method : module.getDeclaredMethods()) {
            if (!method.getName().equals(args[1])) {
                continue;
            }
            Class<?>[] types = method.getParameterTypes();
            if (types.length != args.length - 2) {
                throw new IllegalArgumentException("Expected " + types.length + " arguments");
            }
            Object[] values = new Object[types.length];
            for (int i = 0; i < values.length; i++) {
                values[i] = parse(args[i + 2], types[i]);
            }
            try {
                Object result = method.invoke(null, values);
                if (result instanceof int[] tuple) {
                    System.out.println(Arrays.toString(tuple).replace(" ", "").replace('[', '(').replace(']', ')'));
                } else {
                    System.out.println(result);
                }
            } catch (InvocationTargetException e) {
                Throwable cause = e.getCause();
                if (cause instanceof ArithmeticException || cause instanceof ArrayIndexOutOfBoundsException) {
                    System.out.println("EXC " + cause.getClass().getSimpleName());
                } else {
                    throw e;
                }
            }
            return;
        }
        throw new NoSuchMethodException(args[1]);
    }
}
