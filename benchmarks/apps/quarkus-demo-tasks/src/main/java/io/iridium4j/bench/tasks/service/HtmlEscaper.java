package io.iridium4j.bench.tasks.service;

public final class HtmlEscaper {

  private HtmlEscaper() {
  }

  public static String escape(final String input) {
    if (input == null || input.isEmpty()) {
      return input;
    }
    final StringBuilder out = new StringBuilder(input.length());
    for (int i = 0; i < input.length(); i++) {
      final char c = input.charAt(i);
      switch (c) {
        case '&' -> out.append("&amp;");
        case '<' -> out.append("&lt;");
        case '>' -> out.append("&gt;");
        case '"' -> out.append("&quot;");
        case '\'' -> out.append("&#x27;");
        default -> out.append(c);
      }
    }
    return out.toString();
  }
}
