//go:build darwin || linux || freebsd

package vone

import (
	"runtime"

	"github.com/ebitengine/purego"
)

var defaultLibName = map[bool]string{true: "libveeam_one.dylib", false: "libveeam_one.so"}[runtime.GOOS == "darwin"]

func openLibrary(path string) (uintptr, error) {
	return purego.Dlopen(path, purego.RTLD_NOW|purego.RTLD_GLOBAL)
}
