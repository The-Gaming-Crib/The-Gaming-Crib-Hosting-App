package main

import "syscall"

// shiftHeld reports whether Shift is held down, which brings the menu back.
func shiftHeld() bool {
	r, _, _ := syscall.NewLazyDLL("user32.dll").NewProc("GetAsyncKeyState").Call(0x10)
	return r&0x8000 != 0
}
