//go:build windows

package vone

import "syscall"

const defaultLibName = "veeam_one.dll"

func openLibrary(path string) (uintptr, error) {
	h, err := syscall.LoadLibrary(path)
	return uintptr(h), err
}
