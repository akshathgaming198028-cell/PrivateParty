//go:build ignore

// Recover Go function names from a stripped ELF using the current Go runtime's
// pclntab reader. This avoids relying on the removed ELF .symtab section.
package main

import (
	"debug/elf"
	"debug/gosym"
	"encoding/binary"
	"encoding/json"
	"fmt"
	"os"
	"regexp"
	"sort"
	"strings"
)

type Function struct {
	Entry uint64 `json:"entry"`
	End   uint64 `json:"end"`
	Name  string `json:"name"`
	File  string `json:"file,omitempty"`
	Line  int    `json:"line,omitempty"`
}

type Report struct {
	Architecture string     `json:"architecture"`
	PclntabMagic string     `json:"pclntab_magic"`
	PointerSize  byte       `json:"pointer_size"`
	MinLC        byte       `json:"min_lc"`
	FunctionCount int       `json:"function_count"`
	FileCount     int       `json:"file_count"`
	SourceFiles   []string  `json:"source_files"`
	Functions     []Function `json:"functions"`
}

func main() {
	if len(os.Args) != 2 {
		fmt.Fprintln(os.Stderr, "usage: go run go_pclntab_dump.go <libmatchserver.so>")
		os.Exit(2)
	}
	f, err := elf.Open(os.Args[1])
	if err != nil { panic(err) }
	defer f.Close()

	pclnSection := f.Section(".gopclntab")
	textSection := f.Section(".text")
	if pclnSection == nil || textSection == nil {
		panic("ELF missing .gopclntab or .text")
	}
	pcln, err := pclnSection.Data()
	if err != nil { panic(err) }
	if len(pcln) < 32 { panic("pclntab header too short") }

	lineTable := gosym.NewLineTable(pcln, textSection.Addr)
	table, err := gosym.NewTable(nil, lineTable)
	if err != nil { panic(err) }

	interesting := regexp.MustCompile(`(?i)(bot|npc|training|spawn|match|player|udp|settle|result|battle|room|roster|dummy|fake|ai)`)
	report := Report{
		Architecture: f.Machine.String(),
		PclntabMagic: fmt.Sprintf("0x%08x", binary.LittleEndian.Uint32(pcln[:4])),
		MinLC: pcln[6],
		PointerSize: pcln[7],
		FunctionCount: len(table.Funcs),
		FileCount: len(table.Files),
	}
	for file := range table.Files {
		if strings.Contains(strings.ToLower(file), "libmadoka/match-server") {
			report.SourceFiles = append(report.SourceFiles, file)
		}
	}
	sort.Strings(report.SourceFiles)

	for _, fn := range table.Funcs {
		file, line, _ := table.PCToLine(fn.Entry)
		if !interesting.MatchString(fn.Name + " " + file) &&
			!strings.Contains(strings.ToLower(file), "libmadoka/match-server") {
			continue
		}
		report.Functions = append(report.Functions, Function{
			Entry: fn.Entry, End: fn.End, Name: fn.Name, File: file, Line: line,
		})
		if len(report.Functions) >= 5000 { break }
	}
	enc := json.NewEncoder(os.Stdout)
	enc.SetIndent("", "  ")
	if err := enc.Encode(report); err != nil { panic(err) }
}
