// The driver for Java. It compiles one .java file, calls the public static methods of its class by reflection, and
// follows the driver protocol of docs/contract.md. It needs a JDK.
//
//   java driver.java FILE.java

import java.io.BufferedReader;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileDescriptor;
import java.io.FileOutputStream;
import java.io.InputStreamReader;
import java.io.PrintStream;
import java.lang.reflect.Array;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.lang.reflect.Modifier;
import java.math.BigInteger;
import java.net.URL;
import java.net.URLClassLoader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Base64;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import java.util.stream.Stream;
import javax.tools.ToolProvider;

class RattleAnythingDriver {
  public static void main(String[] args) throws Exception {
    PrintStream answers = new PrintStream(new FileOutputStream(FileDescriptor.out), false, "UTF-8");
    ByteArrayOutputStream printed = new ByteArrayOutputStream();
    System.setOut(new PrintStream(printed, true, "UTF-8"));

    Map<String, Method> functions = new LinkedHashMap<>();
    Map<String, String> skipped = new LinkedHashMap<>();
    find(load(new File(args[0])), functions, skipped);

    if (args.length > 1 && args[1].equals("--describe")) {
      Map<String, Object> listed = new LinkedHashMap<>();
      for (Map.Entry<String, Method> one : functions.entrySet()) {
        listed.put(one.getKey(), Arrays.stream(one.getValue().getParameterTypes()).map(RattleAnythingDriver::typeName).toList());
      }
      answers.println("{\"functions\":" + json(listed) + ",\"skipped\":" + json(skipped) + "}");
      answers.flush();
      return;
    }
    BufferedReader lines = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8));
    for (String line = lines.readLine(); line != null; line = lines.readLine()) {
      String result = answer(functions, (Map<?, ?>) new Reader(line).value());
      System.out.flush();
      if (printed.size() > 0) {
        result += ",\"printed\":" + json(printed.toString("UTF-8"));
        printed.reset();
      }
      answers.println("{" + result + "}");
      answers.flush();
    }
    System.exit(0);
  }

  // ---- finding the functions ----

  static Class<?> load(File source) throws Exception {
    Path out = Files.createTempDirectory("rattle-anything-java");
    Runtime.getRuntime().addShutdownHook(new Thread(() -> {
      try (Stream<Path> all = Files.walk(out)) {
        all.sorted(Comparator.reverseOrder()).forEach(path -> path.toFile().delete());
      } catch (Exception ignored) {
      }
    }));
    // The folder that the file's package starts from, so that its neighbours are found.
    Matcher named = Pattern.compile("(?m)^\\s*package\\s+([\\w.]+)\\s*;").matcher(Files.readString(source.toPath()));
    String prefix = named.find() ? named.group(1) + "." : "";
    File root = source.getAbsoluteFile().getParentFile();
    if (!prefix.isEmpty() && root.getPath().endsWith(File.separator + prefix.substring(0, prefix.length() - 1).replace('.', File.separatorChar))) {
      for (int i = 0; i < prefix.split("\\.").length; i++) root = root.getParentFile();
    }
    if (ToolProvider.getSystemJavaCompiler().run(null, System.err, System.err, "-d", out.toString(), "-sourcepath",
        root.getPath(), "-encoding", "UTF-8", "-proc:none", "-nowarn", source.getPath()) != 0) {
      System.exit(1);
    }
    URLClassLoader loader = new URLClassLoader(new URL[] {out.toUri().toURL()});
    return Class.forName(prefix + source.getName().replaceFirst("\\.java$", ""), true, loader);
  }

  static void find(Class<?> from, Map<String, Method> functions, Map<String, String> skipped) {
    Map<String, List<Method>> named = new TreeMap<>();
    List<String> instance = new ArrayList<>();
    for (Method method : from.getDeclaredMethods()) {
      if (!Modifier.isPublic(method.getModifiers()) || method.isSynthetic()) continue;
      if (!Modifier.isStatic(method.getModifiers())) instance.add(method.getName());
      else if (!(method.getName().equals("main") && method.getReturnType() == void.class))
        named.computeIfAbsent(method.getName(), name -> new ArrayList<>()).add(method);
    }
    for (Map.Entry<String, List<Method>> entry : named.entrySet()) {
      List<Method> all = entry.getValue();
      all.sort(Comparator.comparingInt(Method::getParameterCount).thenComparing(Method::toString));
      for (Method method : all) {
        String name = entry.getKey();
        if (all.size() > 1) name += "/" + method.getParameterCount();
        String why = unsupported(method);
        if (all.stream().filter(other -> other.getParameterCount() == method.getParameterCount()).count() > 1) {
          why = "it is overloaded with the same number of parameters";
        }
        if (why != null) skipped.put(name, why);
        else {
          method.setAccessible(true);
          functions.put(name, method);
        }
      }
    }
    instance.stream().sorted().distinct().filter(name -> !named.containsKey(name)
        && !List.of("equals", "hashCode", "toString").contains(name))
        .forEach(name -> skipped.put(from.getSimpleName() + "." + name, "it is not static"));
  }

  static String unsupported(Method method) {
    for (Class<?> type : method.getParameterTypes()) {
      if (typeName(type) == null) return "it takes " + type.getSimpleName();
    }
    Class<?> returned = method.getReturnType();
    if (returned != void.class && typeName(returned) == null) return "it returns " + returned.getSimpleName();
    return null;
  }

  static String typeName(Class<?> type) {
    if (type == boolean.class) return "bool";
    if (type == byte.class || type == short.class || type == int.class || type == long.class) return "int";
    if (type == float.class || type == double.class) return "float";
    if (type == char.class || type == String.class || type == byte[].class) return "str";
    if (type == Boolean.class) return "bool?";
    if (type == Integer.class || type == Long.class) return "int?";
    if (type == Double.class) return "float?";
    if (type.isArray()) {
      String item = typeName(type.getComponentType());
      return item == null ? null : "list " + item;
    }
    return null;
  }

  // ---- answering calls ----

  /** One member of the answer: "ok" or "error". */
  static String answer(Map<String, Method> functions, Map<?, ?> call) throws Exception {
    Method method = functions.get((String) call.get("fn"));
    List<?> given = (List<?>) call.get("args");
    if (method == null || given.size() != method.getParameterCount()) {
      return "\"error\":" + json("BadCall: no such function with that many arguments");
    }
    Object[] arguments = new Object[given.size()];
    for (int i = 0; i < arguments.length; i++) {
      try {
        arguments[i] = decode(given.get(i), method.getParameterTypes()[i]);
      } catch (RuntimeException e) {
        return "\"error\":" + json("OutOfRange: argument " + (i + 1) + " does not fit " + method.getParameterTypes()[i].getSimpleName());
      }
    }
    try {
      Object value = method.invoke(null, arguments);
      return "\"ok\":" + json(value);
    } catch (InvocationTargetException thrown) {
      Throwable error = thrown.getCause();
      // An Error, such as a stack that overflows, counts as a crash.
      if (!(error instanceof Exception)) Runtime.getRuntime().halt(134);
      String message = error.getMessage();
      return "\"error\":" + json(error.getClass().getSimpleName() + (message == null ? "" : ": " + message));
    }
  }

  static Object decode(Object given, Class<?> type) {
    if (given == null) {
      if (type.isPrimitive()) throw new IllegalArgumentException();
      return null;
    }
    if (type == boolean.class || type == Boolean.class) return (Boolean) given;
    if (type == byte.class) return whole(given).byteValueExact();
    if (type == short.class) return whole(given).shortValueExact();
    if (type == int.class || type == Integer.class) return whole(given).intValueExact();
    if (type == long.class || type == Long.class) return whole(given).longValueExact();
    if (type == float.class) return (float) real(given);
    if (type == double.class || type == Double.class) return real(given);
    if (type == String.class) return (String) given;
    if (type == char.class) {
      String text = (String) given;
      if (text.length() != 1) throw new IllegalArgumentException();
      return text.charAt(0);
    }
    if (type == byte[].class) {
      if (given instanceof Map<?, ?> packed) return Base64.getDecoder().decode((String) packed.get("$bytes"));
      return ((String) given).getBytes(StandardCharsets.UTF_8);
    }
    List<?> items = (List<?>) given;
    Object array = Array.newInstance(type.getComponentType(), items.size());
    for (int i = 0; i < items.size(); i++) Array.set(array, i, decode(items.get(i), type.getComponentType()));
    return array;
  }

  static BigInteger whole(Object given) {
    return new BigInteger(((Number) given).text());
  }

  static double real(Object given) {
    if (given instanceof Map<?, ?> special) {
      return switch ((String) special.get("$float")) {
        case "nan" -> Double.NaN;
        case "inf" -> Double.POSITIVE_INFINITY;
        default -> Double.NEGATIVE_INFINITY;
      };
    }
    return Double.parseDouble(((Number) given).text());
  }

  // ---- JSON ----

  record Number(String text) {}

  static String json(Object value) {
    if (value == null) return "null";
    if (value instanceof String text) return quote(text);
    if (value instanceof Character one) return quote(one.toString());
    if (value instanceof Double || value instanceof Float) {
      double number = ((java.lang.Number) value).doubleValue();
      if (Double.isNaN(number)) return "{\"$float\":\"nan\"}";
      if (Double.isInfinite(number)) return number > 0 ? "{\"$float\":\"inf\"}" : "{\"$float\":\"-inf\"}";
      return Double.toString(number);
    }
    if (value instanceof byte[] bytes) return "{\"$bytes\":\"" + Base64.getEncoder().encodeToString(bytes) + "\"}";
    if (value instanceof Map<?, ?> map) {
      List<String> all = new ArrayList<>();
      map.forEach((key, item) -> all.add(quote((String) key) + ":" + json(item)));
      return "{" + String.join(",", all) + "}";
    }
    if (value instanceof List<?> list) return "[" + String.join(",", list.stream().map(RattleAnythingDriver::json).toList()) + "]";
    if (value.getClass().isArray()) {
      List<String> all = new ArrayList<>();
      for (int i = 0; i < Array.getLength(value); i++) all.add(json(Array.get(value, i)));
      return "[" + String.join(",", all) + "]";
    }
    return value.toString();
  }

  /** A Java string may hold half of a surrogate pair, which is no text: such a string is written as its UTF-16 units. */
  static String quote(String text) {
    if (!StandardCharsets.UTF_8.newEncoder().canEncode(text)) {
      return "{\"$utf16\":" + json(text.chars().boxed().toList()) + "}";
    }
    StringBuilder out = new StringBuilder("\"");
    for (int i = 0; i < text.length(); i++) {
      char c = text.charAt(i);
      if (c == '"' || c == '\\') out.append('\\').append(c);
      else if (c < 32) out.append(String.format("\\u%04x", (int) c));
      else out.append(c);
    }
    return out.append('"').toString();
  }

  /** Reads the compact JSON that rattle-anything writes. Numbers keep their text. */
  static final class Reader {
    private final String text;
    private int at;

    Reader(String text) {
      this.text = text;
    }

    Object value() {
      char c = text.charAt(at);
      if (c == '"') return string();
      if (c == '[' || c == '{') {
        at++;
        List<Object> list = new ArrayList<>();
        Map<String, Object> map = new LinkedHashMap<>();
        while (text.charAt(at) != ']' && text.charAt(at) != '}') {
          if (c == '[') list.add(value());
          else {
            String key = string();
            at++;
            map.put(key, value());
          }
          if (text.charAt(at) == ',') at++;
        }
        at++;
        return c == '[' ? list : map;
      }
      int from = at;
      while (at < text.length() && ",]}".indexOf(text.charAt(at)) < 0) at++;
      String word = text.substring(from, at);
      return switch (word) {
        case "true" -> true;
        case "false" -> false;
        case "null" -> null;
        default -> new Number(word);
      };
    }

    private String string() {
      StringBuilder out = new StringBuilder();
      for (at++; text.charAt(at) != '"'; at++) {
        char c = text.charAt(at);
        if (c == '\\') {
          c = text.charAt(++at);
          if (c == 'u') {
            c = (char) Integer.parseInt(text.substring(at + 1, at + 5), 16);
            at += 4;
          } else {
            c = switch (c) {
              case 'n' -> '\n';
              case 't' -> '\t';
              case 'r' -> '\r';
              case 'b' -> '\b';
              case 'f' -> '\f';
              default -> c;
            };
          }
        }
        out.append(c);
      }
      at++;
      return out.toString();
    }
  }
}
