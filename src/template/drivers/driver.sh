#!/bin/sh
# The driver for C. It builds a program that calls the functions of one .c file, and follows the driver protocol of
# docs/contract.md.
#
#   sh driver.sh FILE.c
#
# The program is .rattle-anything/run/c/driver. gcc lists the functions of the file (-aux-info), _Generic says what
# their types are, and the file is compiled into the program as it is.
set -eu
[ $# = 1 ] || { echo "usage: sh driver.sh FILE.c" >&2; exit 2; }
source=$(cd "$(dirname "$1")" && pwd)/$(basename "$1")
out=.rattle-anything/run/c
mkdir -p "$out"
compile() { gcc -std=gnu11 -w -O1 -Dmain=ra_original_main "$@"; }
compile -aux-info "$out/declared" -c -o "$out/original.o" "$source"

# One line for each function that is defined in the file and isn't static: name|returns|takes|takes..
awk -v file="/* $source:" '
  index($0, file) != 1 { next }
  {
    rest = substr($0, length(file) + 1)
    if (rest !~ /^[0-9]+:[NOI]F \*\/ extern /) next
    sub(/^[^\/]*\*\/ extern /, "", rest)
    sub(/; \/\*.*$/, "", rest)
    if (!match(rest, /[A-Za-z_][A-Za-z0-9_]* \(/)) next
    name = substr(rest, RSTART, RLENGTH - 2)
    if (name == "ra_original_main") next
    returns = substr(rest, 1, RSTART - 1)
    takes = substr(rest, RSTART + RLENGTH)
    sub(/\)$/, "", takes)
    sub(/ +$/, "", returns)
    if (returns ~ /\(/ || takes ~ /\(/) { print name "|?"; next }
    # gcc writes the names of the parameters after their types, and "const const" for a const typedef.
    count = split(takes, all, /, /)
    takes = ""
    for (i = 1; i <= count; i++) {
      one = all[i]
      gsub(/const const /, "const ", one)
      if (one ~ /\]$/) one = "an array"
      else if (one != "void" && one != "...") sub(/ *[A-Za-z_][A-Za-z0-9_]*$/, "", one)
      takes = takes (i > 1 ? "|" : "") one
    }
    print name "|" returns "|" takes
  }
' "$out/declared" > "$out/functions"

# The kind of each type, asked of the compiler.
awk -F '|' '{ for (i = 2; i <= NF; i++) if ($i != "" && $i != "void" && $i != "?" && $i != "..." && $i != "an array") print $i }' \
  "$out/functions" | sort -u > "$out/types"
{
  printf '#include "%s"\n#include <stdio.h>\n' "$source"
  cat <<'END_C'
#define RA_KIND(T) _Generic(*(T *)0, _Bool: "bool", char: "int", signed char: "int", short: "int", int: "int", \
  long: "int", long long: "int", unsigned char: "nat", unsigned short: "nat", unsigned: "nat", unsigned long: "nat", \
  unsigned long long: "nat", float: "float", double: "float", const char *: "str", char *: "buffer", default: "no")
#undef main
int main(void) {
END_C
  while IFS= read -r type; do printf '  puts(RA_KIND(%s));\n' "$type"; done < "$out/types"
  printf '  return 0;\n}\n'
} > "$out/probe.c"
compile -o "$out/probe" "$out/probe.c" -lm
"$out/probe" > "$out/kinds"
paste -d '|' "$out/types" "$out/kinds" > "$out/typed"

# A wrapper for each function that can be called, and the reason for each that can't.
awk -F '|' '
  FILENAME ~ /typed$/ { kind[$1] = $2; next }
  {
    name = $1; returns = $2; why = ""; types = ""; body = ""; pass = ""
    if (returns == "?") why = "it takes or returns a function pointer"
    count = 0
    if (why == "" && !(NF == 3 && $3 == "void")) {
      for (i = 3; i <= NF && why == ""; i++) {
        of = kind[$i]
        if ($i == "...") why = "it takes a variable number of arguments"
        else if ($i == "") why = "its parameters are not declared"
        else if (of == "buffer") why = "it takes " $i ", which it may write to"
        else if (of == "" || of == "no") why = "it takes " $i
        else {
          types = types (count ? "," : "") "\"" of "\""
          body = body sprintf("  __typeof__(%s) a%d = ra_%s(&args[%d]%s);\n", $i, count, of, count, of == "int" || of == "nat" ? ", sizeof(" $i ")" : "")
          pass = pass (count ? ", " : "") "a" count
          count++
        }
      }
    }
    if (why == "" && returns != "void") {
      of = kind[returns]
      if (of == "" || of == "no") why = "it returns " returns
    }
    if (why != "") { skipped = skipped (skipped == "" ? "" : ",") "\"" name "\":\"" why "\""; next }
    call = name "(" pass ")"
    if (returns == "void") call = call ";\n  ra_add(\"null\");"
    else call = "ra_put_" (of == "buffer" ? "str" : of) "(" call ");"
    printf "static void ra_call_%s(ra_value *args) {\n%s  if (ra_bad) return;\n  ra_begin();\n  %s\n}\n\n", name, body, call
    table = table sprintf("  {\"%s\", %d, ra_call_%s},\n", name, count, name)
    functions = functions (functions == "" ? "" : ",") "\"" name "\":[" types "]"
  }
  END {
    listed = "{\"functions\":{" functions "},\"skipped\":{" skipped "}}"
    gsub(/"/, "\\\"", listed)
    printf "static const ra_function ra_table[] = {\n%s  {0, 0, 0},\n};\n", table
    printf "static const char *ra_described = \"%s\";\n", listed
  }
' "$out/typed" "$out/functions" > "$out/table.h"

{
  printf '#include "%s"\n' "$source"
  cat <<'END_C'
#undef main
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

/* One argument: its number or text, and the bytes of a text. */
typedef struct { char kind; char *text; size_t length; } ra_value;
typedef struct { const char *name; int count; void (*call)(ra_value *); } ra_function;

static char *ra_answer;
static size_t ra_used, ra_room;
static int ra_bad, ra_inside;
static const char *ra_why;

static void *ra_more(void *old, size_t size) {
  void *new = realloc(old, size ? size : 1);
  if (!new) _exit(72);
  return new;
}

static void ra_put(const char *bytes, size_t length) {
  if (ra_used + length + 1 > ra_room) ra_answer = ra_more(ra_answer, ra_room = 2 * (ra_used + length + 1));
  memcpy(ra_answer + ra_used, bytes, length);
  ra_used += length;
  ra_answer[ra_used] = 0;
}

static void ra_add(const char *text) { ra_put(text, strlen(text)); }

static void ra_begin(void) {
  ra_add("\"ok\":");
  ra_inside = 1;
}

static void ra_fail(int at, const char *why) {
  if (!ra_bad) ra_bad = at + 1, ra_why = why;
}

static _Bool ra_bool(ra_value *v) {
  return v->kind == 't';
}

static long long ra_int(ra_value *v, size_t size) {
  errno = 0;
  long long n = strtoll(v->text, 0, 10);
  long long most = size >= 8 ? INT64_MAX : ((long long)1 << (8 * size - 1)) - 1;
  if (v->kind != 'n' || errno || n > most || n < -most - 1) ra_fail(0, "OutOfRange: an argument does not fit its type");
  return n;
}

static unsigned long long ra_nat(ra_value *v, size_t size) {
  errno = 0;
  unsigned long long n = strtoull(v->text, 0, 10);
  unsigned long long most = size >= 8 ? UINT64_MAX : ((unsigned long long)1 << (8 * size)) - 1;
  if (v->kind != 'n' || errno || v->text[0] == '-' || n > most) ra_fail(0, "OutOfRange: an argument does not fit its type");
  return n;
}

static double ra_float(ra_value *v) {
  return strtod(v->text, 0);
}

/* A copy of exactly the text and its zero byte, so that reading past it is more likely to be noticed. */
static char *ra_str(ra_value *v) {
  if (v->kind != 's') ra_fail(0, "BadArgument: not a string");
  else if (memchr(v->text, 0, v->length)) ra_fail(0, "BadArgument: a C string cannot hold a zero byte");
  char *copy = ra_more(0, v->length + 1);
  memcpy(copy, v->text ? v->text : "", v->length);
  copy[v->length] = 0;
  return copy;
}

static void ra_put_bool(_Bool value) { ra_add(value ? "true" : "false"); }

static void ra_put_int(long long value) {
  char text[32];
  snprintf(text, sizeof text, "%lld", value);
  ra_add(text);
}

static void ra_put_nat(unsigned long long value) {
  char text[32];
  snprintf(text, sizeof text, "%llu", value);
  ra_add(text);
}

static void ra_put_float(double value) {
  char text[40];
  if (value != value) { ra_add("{\"$float\":\"nan\"}"); return; }
  if (value - value != 0) { ra_add(value > 0 ? "{\"$float\":\"inf\"}" : "{\"$float\":\"-inf\"}"); return; }
  for (int digits = 1; digits <= 17; digits++) {
    snprintf(text, sizeof text, "%.*g", digits, value);
    if (strtod(text, 0) == value) break;
  }
  ra_add(text);
  if (!strpbrk(text, ".e")) ra_add(".0");
}

static int ra_utf8(const unsigned char *s, size_t n) {
  for (size_t i = 0; i < n;) {
    unsigned c = s[i];
    int more = c < 0x80 ? 0 : c >= 0xc2 && c <= 0xdf ? 1 : c >= 0xe0 && c <= 0xef ? 2 : c >= 0xf0 && c <= 0xf4 ? 3 : -1;
    if (more < 0 || i + more >= n) return 0;
    for (int k = 1; k <= more; k++)
      if ((s[i + k] & 0xc0) != 0x80) return 0;
    if ((c == 0xe0 && s[i + 1] < 0xa0) || (c == 0xed && s[i + 1] > 0x9f) || (c == 0xf0 && s[i + 1] < 0x90) ||
        (c == 0xf4 && s[i + 1] > 0x8f))
      return 0;
    i += more + 1;
  }
  return 1;
}

static void ra_put_text(const char *value, size_t length) {
  const unsigned char *s = (const unsigned char *)value;
  if (ra_utf8(s, length)) {
    ra_add("\"");
    for (size_t i = 0; i < length; i++) {
      char escape[8];
      if (s[i] == '"' || s[i] == '\\') snprintf(escape, sizeof escape, "\\%c", s[i]);
      else if (s[i] < 32) snprintf(escape, sizeof escape, "\\u%04x", s[i]);
      else { ra_put(value + i, 1); continue; }
      ra_add(escape);
    }
    ra_add("\"");
    return;
  }
  const char *digits = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
  ra_add("{\"$bytes\":\"");
  for (size_t i = 0; i < length; i += 3) {
    unsigned long group = (unsigned long)s[i] << 16;
    if (i + 1 < length) group |= (unsigned long)s[i + 1] << 8;
    if (i + 2 < length) group |= s[i + 2];
    char four[4] = {digits[group >> 18], digits[(group >> 12) & 63], i + 1 < length ? digits[(group >> 6) & 63] : '=',
                    i + 2 < length ? digits[group & 63] : '='};
    ra_put(four, 4);
  }
  ra_add("\"}");
}

static void ra_put_str(const char *value) {
  if (value) ra_put_text(value, strlen(value));
  else ra_add("null");
}

#include "table.h"

/* ---- reading a call, which is compact JSON as rattle-anything writes it ---- */

static char *ra_at;

static void ra_space(void) {
  while (*ra_at == ' ' || *ra_at == ',' || *ra_at == ':' || *ra_at == '\n') ra_at++;
}

static unsigned ra_hex(void) {
  unsigned value = 0;
  for (int i = 0; i < 4 && *ra_at; i++, ra_at++)
    value = value * 16 + (*ra_at <= '9' ? *ra_at - '0' : (*ra_at | 32) - 'a' + 10);
  return value;
}

/* Reads a string in place: it only gets shorter. */
static ra_value ra_string(void) {
  char *to = ++ra_at;
  ra_value out = {'s', to, 0};
  while (*ra_at && *ra_at != '"') {
    if (*ra_at != '\\') { *to++ = *ra_at++; continue; }
    char c = ra_at[1];
    ra_at += 2;
    if (c == 'u') {
      unsigned point = ra_hex();
      if (point >= 0xd800 && point < 0xdc00 && ra_at[0] == '\\' && ra_at[1] == 'u') {
        ra_at += 2;
        point = 0x10000 + ((point - 0xd800) << 10) + (ra_hex() - 0xdc00);
      }
      if (point < 0x80) *to++ = point;
      else if (point < 0x800) *to++ = 0xc0 | point >> 6, *to++ = 0x80 | (point & 63);
      else if (point < 0x10000) *to++ = 0xe0 | point >> 12, *to++ = 0x80 | ((point >> 6) & 63), *to++ = 0x80 | (point & 63);
      else *to++ = 0xf0 | point >> 18, *to++ = 0x80 | ((point >> 12) & 63), *to++ = 0x80 | ((point >> 6) & 63), *to++ = 0x80 | (point & 63);
    } else {
      *to++ = c == 'n' ? '\n' : c == 't' ? '\t' : c == 'r' ? '\r' : c == 'b' ? '\b' : c == 'f' ? '\f' : c;
    }
  }
  if (*ra_at) ra_at++;
  out.length = to - out.text;
  *to = 0;
  return out;
}

static size_t ra_unpack(char *text) {
  unsigned long group = 0;
  int bits = 0;
  char *to = text;
  for (char *from = text; *from && *from != '='; from++) {
    char c = *from;
    int six = c >= 'A' && c <= 'Z' ? c - 'A' : c >= 'a' && c <= 'z' ? c - 'a' + 26 : c >= '0' && c <= '9' ? c - '0' + 52 : c == '+' ? 62 : 63;
    group = group << 6 | six;
    if ((bits += 6) >= 8) *to++ = group >> (bits -= 8);
  }
  *to = 0;
  return to - text;
}

static ra_value ra_read(void) {
  ra_space();
  if (*ra_at == '"') return ra_string();
  if (*ra_at == '{') {
    ra_at++;
    ra_space();
    ra_value key = ra_string();
    ra_value inner = ra_read();
    while (*ra_at && *ra_at != '}') ra_at++;
    if (*ra_at) ra_at++;
    if (!strcmp(key.text, "$bytes")) inner.length = ra_unpack(inner.text);
    if (!strcmp(key.text, "$float")) inner.kind = 'n';
    return inner;
  }
  ra_value out = {*ra_at == 't' || *ra_at == 'f' || *ra_at == 'n' ? *ra_at : 'n', ra_at, 0};
  if (*ra_at == 'n') out.kind = '0';
  while (*ra_at && !strchr(",]} \n", *ra_at)) ra_at++;
  return out;
}

static void ra_quit(void) {
  if (ra_inside) _exit(71);
}

int main(int argc, char **argv) {
  if (argc > 1 && !strcmp(argv[1], "--describe")) {
    puts(ra_described);
    return 0;
  }
  FILE *answers = fdopen(dup(1), "w");
  FILE *printed = tmpfile();
  if (!answers || !printed || dup2(fileno(printed), 1) < 0) return 72;
  atexit(ra_quit);
  char *line = 0;
  size_t room = 0;
  while (getline(&line, &room, stdin) > 0) {
    /* {"fn":"name","args":[..]} */
    ra_value args[64];
    char *name = "";
    int count = 0;
    for (ra_at = strchr(line, '{') ? strchr(line, '{') + 1 : line; *ra_at; ) {
      ra_space();
      if (*ra_at != '"') break;
      ra_value key = ra_string();
      ra_space();
      if (!strcmp(key.text, "fn") && *ra_at == '"') name = ra_string().text;
      else if (!strcmp(key.text, "args") && *ra_at == '[') {
        ra_at++;
        for (ra_space(); *ra_at && *ra_at != ']' && count < 64; ra_space()) args[count++] = ra_read();
        if (*ra_at) ra_at++;
      } else ra_read();
    }
    const ra_function *function = ra_table;
    while (function->name && strcmp(function->name, name)) function++;
    ra_used = ra_bad = 0;
    ra_add("");
    if (!function->name || function->count != count) {
      ra_add("\"error\":\"BadCall: no such function with that many arguments\"");
    } else {
      function->call(args);
      ra_inside = 0;
      if (ra_bad) {
        ra_used = 0;
        ra_add("\"error\":");
        ra_put_str(ra_why);
      }
    }
    fflush(stdout);
    off_t size = lseek(1, 0, SEEK_CUR);
    if (size > 0) {
      char *said = ra_more(0, size);
      if (pread(1, said, size, 0) == size) {
        ra_add(",\"printed\":");
        ra_put_text(said, size);
      }
      free(said);
      if (ftruncate(1, 0) || lseek(1, 0, SEEK_SET)) return 72;
    }
    fprintf(answers, "{%s}\n", ra_answer);
    fflush(answers);
  }
  _exit(0);
}
END_C
} > "$out/main.c"
compile -o "$out/driver" "$out/main.c" -lm
