// The driver for Go. It builds a program that calls the exported functions of one package, and follows the driver
// protocol of docs/contract.md.
//
//	go run driver.go FILE.go             the functions declared in that file
//	go run driver.go --package IMPORT    all the functions of a package
//
// The program is .rattle-anything/run/go/driver: this file, and a table of the functions that go/types found.
package main

import (
	"bufio"
	"bytes"
	"encoding/base64"
	"encoding/json"
	"fmt"
	"go/importer"
	"go/token"
	"go/types"
	"io"
	"math"
	"os"
	"os/exec"
	"path/filepath"
	"reflect"
	"runtime"
	"sort"
	"strconv"
	"strings"
	"unicode/utf8"
)

// Both are filled in by the generated table.go.
var table map[string]any
var described string

func main() {
	if table == nil {
		generate(os.Args[1:])
	} else if len(os.Args) > 1 && os.Args[1] == "--describe" {
		fmt.Println(described)
	} else {
		serve()
	}
}

func fail(format string, values ...any) {
	fmt.Fprintf(os.Stderr, format+"\n", values...)
	os.Exit(1)
}

// ---- building the program ----

func generate(arguments []string) {
	dir, pattern, only := ".", "", ""
	switch {
	case len(arguments) == 2 && arguments[0] == "--package":
		pattern = arguments[1]
	case len(arguments) == 1 && strings.HasSuffix(arguments[0], ".go"):
		dir, pattern, only = filepath.Dir(arguments[0]), ".", filepath.Base(arguments[0])
		if _, err := os.Stat(arguments[0]); err != nil {
			fail("%v", err)
		}
	default:
		fail("usage: go run driver.go FILE.go, or --package IMPORT")
	}

	list := exec.Command("go", "list", "-export", "-json=ImportPath,Name,Export", pattern)
	list.Dir, list.Stderr = dir, os.Stderr
	said, err := list.Output()
	if err != nil {
		fail("go list failed. A file has to be in a module: go mod init NAME")
	}
	var found struct{ ImportPath, Name, Export string }
	if err := json.Unmarshal(said, &found); err != nil {
		fail("go list: %v", err)
	}
	if found.Name == "main" {
		fail("package main cannot be imported: move the functions into a package of their own")
	}

	files := token.NewFileSet()
	load := importer.ForCompiler(files, "gc", func(string) (io.ReadCloser, error) { return os.Open(found.Export) })
	pkg, err := load.Import(found.ImportPath)
	if err != nil {
		fail("cannot read the types of %s: %v", found.ImportPath, err)
	}

	functions, skipped := map[string][]string{}, map[string]string{}
	var names []string
	for _, name := range pkg.Scope().Names() {
		object := pkg.Scope().Lookup(name)
		if !object.Exported() || only != "" && filepath.Base(files.Position(object.Pos()).Filename) != only {
			continue
		}
		switch object := object.(type) {
		case *types.Func:
			of, why := signature(object.Type().(*types.Signature), pkg)
			if why != "" {
				skipped[name] = why
				continue
			}
			functions[name] = of
			names = append(names, name)
		case *types.TypeName:
			if named, ok := object.Type().(*types.Named); ok && !object.IsAlias() {
				for i := range named.NumMethods() {
					if method := named.Method(i); method.Exported() {
						skipped[name+"."+method.Name()] = "a method, and only plain functions are called"
					}
				}
			}
		}
	}

	sort.Strings(names)
	alias := "original"
	if len(names) == 0 {
		alias = "_"
	}
	var out strings.Builder
	fmt.Fprintf(&out, "package main\n\nimport %s %q\n\nfunc init() {\n\ttable = map[string]any{\n", alias, found.ImportPath)
	for _, name := range names {
		fmt.Fprintf(&out, "\t\t%q: original.%s,\n", name, name)
	}
	listed, _ := json.Marshal(map[string]any{"functions": functions, "skipped": skipped})
	fmt.Fprintf(&out, "\t}\n\tdescribed = %s\n}\n", strconv.Quote(string(listed)))

	_, self, _, _ := runtime.Caller(0)
	source, err := os.ReadFile(self)
	if err != nil {
		fail("%v", err)
	}
	folder, err := filepath.Abs(filepath.Join(".rattle-anything", "run", "go"))
	if err != nil {
		fail("%v", err)
	}
	main, generated := filepath.Join(folder, "main.go"), filepath.Join(folder, "table.go")
	if err := os.MkdirAll(folder, 0o755); err != nil {
		fail("%v", err)
	}
	for path, contents := range map[string][]byte{main: source, generated: []byte(out.String())} {
		if err := os.WriteFile(path, contents, 0o644); err != nil {
			fail("%v", err)
		}
	}
	build := exec.Command("go", "build", "-o", filepath.Join(folder, "driver"), main, generated)
	build.Dir, build.Stdout, build.Stderr = dir, os.Stderr, os.Stderr
	if err := build.Run(); err != nil {
		fail("go build failed")
	}
}

var errorType = types.Universe.Lookup("error").Type()

// The types of the parameters as rattle-anything names them, or why the function can't be called.
func signature(of *types.Signature, pkg *types.Package) ([]string, string) {
	if of.TypeParams().Len() > 0 {
		return nil, "it is generic"
	}
	parameters := []string{}
	for i := range of.Params().Len() {
		at := of.Params().At(i).Type()
		name := typeName(at)
		if name == "" {
			return nil, "it takes " + types.TypeString(at, types.RelativeTo(pkg))
		}
		parameters = append(parameters, name)
	}
	for i := range of.Results().Len() {
		at := of.Results().At(i).Type()
		if typeName(at) == "" && !(i == of.Results().Len()-1 && types.Identical(at, errorType)) {
			return nil, "it returns " + types.TypeString(at, types.RelativeTo(pkg))
		}
	}
	return parameters, ""
}

func typeName(of types.Type) string {
	switch under := of.Underlying().(type) {
	case *types.Basic:
		switch info := under.Info(); {
		case info&types.IsBoolean != 0:
			return "bool"
		case info&types.IsUnsigned != 0:
			return "nat"
		case info&types.IsInteger != 0:
			return "int"
		case info&types.IsFloat != 0:
			return "float"
		case info&types.IsString != 0:
			return "str"
		}
	case *types.Slice:
		if item, ok := under.Elem().Underlying().(*types.Basic); ok && item.Kind() == types.Uint8 {
			return "str"
		}
		if item := typeName(under.Elem()); item != "" {
			return "list " + item
		}
	}
	return ""
}

// ---- answering calls ----

func serve() {
	out := os.Stdout
	captured, err := os.CreateTemp("", "rattle-anything-printed")
	if err != nil {
		fail("%v", err)
	}
	os.Remove(captured.Name())
	os.Stdout = captured
	lines := bufio.NewReader(os.Stdin)
	for {
		line, err := lines.ReadBytes('\n')
		if len(bytes.TrimSpace(line)) > 0 {
			result := answer(line)
			if size, _ := captured.Seek(0, io.SeekCurrent); size > 0 {
				printed := make([]byte, size)
				captured.ReadAt(printed, 0)
				captured.Truncate(0)
				captured.Seek(0, io.SeekStart)
				result += `,"printed":` + text(string(printed))
			}
			fmt.Fprintf(out, "{%s}\n", result)
		}
		if err != nil {
			return
		}
	}
}

// One member of the answer: "ok" or "error".
func answer(line []byte) (result string) {
	defer func() {
		if why := recover(); why != nil {
			result = `"error":` + text(fmt.Sprintf("panic: %v", why))
		}
	}()
	var call struct {
		Fn   string
		Args []any
	}
	reader := json.NewDecoder(bytes.NewReader(line))
	reader.UseNumber()
	if err := reader.Decode(&call); err != nil {
		return `"error":` + text("BadCall: "+err.Error())
	}
	function := reflect.ValueOf(table[call.Fn])
	if !function.IsValid() {
		return `"error":` + text("BadCall: there is no function "+call.Fn)
	}
	of := function.Type()
	if len(call.Args) != of.NumIn() {
		return `"error":` + text(fmt.Sprintf("BadCall: %s takes %d arguments", call.Fn, of.NumIn()))
	}
	arguments := make([]reflect.Value, len(call.Args))
	for i, given := range call.Args {
		value := reflect.New(of.In(i)).Elem()
		if !decode(given, value) {
			return `"error":` + text(fmt.Sprintf("OutOfRange: argument %d does not fit %s", i+1, of.In(i)))
		}
		arguments[i] = value
	}
	var results []reflect.Value
	if of.IsVariadic() {
		results = function.CallSlice(arguments)
	} else {
		results = function.Call(arguments)
	}
	if n := len(results); n > 0 && of.Out(n-1) == reflect.TypeOf((*error)(nil)).Elem() {
		if !results[n-1].IsNil() {
			return `"error":` + text("error: "+results[n-1].Interface().(error).Error())
		}
		results = results[:n-1]
	}
	switch len(results) {
	case 0:
		return `"ok":null`
	case 1:
		return `"ok":` + encode(results[0])
	}
	all := make([]string, len(results))
	for i, value := range results {
		all[i] = encode(value)
	}
	return `"ok":[` + strings.Join(all, ",") + "]"
}

func decode(given any, into reflect.Value) bool {
	switch into.Kind() {
	case reflect.Bool:
		value, ok := given.(bool)
		into.SetBool(value)
		return ok
	case reflect.Int, reflect.Int8, reflect.Int16, reflect.Int32, reflect.Int64:
		number, _ := given.(json.Number)
		value, err := strconv.ParseInt(string(number), 10, into.Type().Bits())
		into.SetInt(value)
		return err == nil
	case reflect.Uint, reflect.Uint8, reflect.Uint16, reflect.Uint32, reflect.Uint64, reflect.Uintptr:
		number, _ := given.(json.Number)
		value, err := strconv.ParseUint(string(number), 10, into.Type().Bits())
		into.SetUint(value)
		return err == nil
	case reflect.Float32, reflect.Float64:
		number, _ := given.(json.Number)
		word := string(number)
		if special, ok := given.(map[string]any); ok {
			word, _ = special["$float"].(string)
		}
		value, err := strconv.ParseFloat(word, into.Type().Bits())
		into.SetFloat(value)
		return err == nil
	case reflect.String:
		value, ok := octets(given)
		into.SetString(string(value))
		return ok
	case reflect.Slice:
		if into.Type().Elem().Kind() == reflect.Uint8 {
			value, ok := octets(given)
			into.SetBytes(value)
			return ok
		}
		items, ok := given.([]any)
		into.Set(reflect.MakeSlice(into.Type(), len(items), len(items)))
		for i, item := range items {
			ok = decode(item, into.Index(i)) && ok
		}
		return ok
	}
	return false
}

func octets(given any) ([]byte, bool) {
	switch given := given.(type) {
	case string:
		return []byte(given), true
	case map[string]any:
		word, ok := given["$bytes"].(string)
		value, err := base64.StdEncoding.DecodeString(word)
		return value, ok && err == nil
	}
	return nil, false
}

func packed(value []byte) string {
	return `{"$bytes":"` + base64.StdEncoding.EncodeToString(value) + `"}`
}

func text(value string) string {
	if !utf8.ValidString(value) {
		return packed([]byte(value))
	}
	var out bytes.Buffer
	writer := json.NewEncoder(&out)
	writer.SetEscapeHTML(false)
	writer.Encode(value)
	return strings.TrimSuffix(out.String(), "\n")
}

func encode(value reflect.Value) string {
	switch value.Kind() {
	case reflect.Bool:
		return strconv.FormatBool(value.Bool())
	case reflect.Int, reflect.Int8, reflect.Int16, reflect.Int32, reflect.Int64:
		return strconv.FormatInt(value.Int(), 10)
	case reflect.Uint, reflect.Uint8, reflect.Uint16, reflect.Uint32, reflect.Uint64, reflect.Uintptr:
		return strconv.FormatUint(value.Uint(), 10)
	case reflect.Float32, reflect.Float64:
		number := value.Float()
		switch {
		case math.IsNaN(number):
			return `{"$float":"nan"}`
		case math.IsInf(number, 1):
			return `{"$float":"inf"}`
		case math.IsInf(number, -1):
			return `{"$float":"-inf"}`
		}
		out := strconv.FormatFloat(number, 'g', -1, 64)
		if !strings.ContainsAny(out, ".e") {
			out += ".0"
		}
		return out
	case reflect.String:
		return text(value.String())
	}
	if value.Type().Elem().Kind() == reflect.Uint8 {
		return packed(value.Bytes())
	}
	all := make([]string, value.Len())
	for i := range all {
		all[i] = encode(value.Index(i))
	}
	return "[" + strings.Join(all, ",") + "]"
}
