// fwd: root TCP forwarder for the J7 test. Listens on 127.0.0.1:443 and copies each
// connection to 127.0.0.1:8443 (the offline server's TLS listener). Replaces iptables
// REDIRECT, which the J7 kernel refuses. Usage (as root): fwd [listen] [target]
package main

import (
	"io"
	"log"
	"net"
	"os"
)

func main() {
	listen, target := "127.0.0.1:443", "127.0.0.1:8443"
	if len(os.Args) > 1 {
		listen = os.Args[1]
	}
	if len(os.Args) > 2 {
		target = os.Args[2]
	}
	ln, err := net.Listen("tcp", listen)
	if err != nil {
		log.Fatal(err)
	}
	log.Printf("fwd %s -> %s", listen, target)
	for {
		c, err := ln.Accept()
		if err != nil {
			continue
		}
		go func(c net.Conn) {
			defer c.Close()
			t, err := net.Dial("tcp", target)
			if err != nil {
				return
			}
			defer t.Close()
			go io.Copy(t, c)
			io.Copy(c, t)
		}(c)
	}
}
