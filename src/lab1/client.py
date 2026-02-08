#!/usr/bin/env python3

# -----------------------------------------------------------------------------
# Distributed Systems (TDDD25)
# -----------------------------------------------------------------------------
# Author: Sergiu Rafiliu (sergiu.rafiliu@liu.se)
# Modified: 16 March 2017
#
# Copyright 2012-2017 Linkoping University
# -----------------------------------------------------------------------------
"""Client reader/writer for a fortune database."""

import sys
import socket
import json
import argparse

# -----------------------------------------------------------------------------
# Initialize and read the command line arguments
# -----------------------------------------------------------------------------
"""
References:
https://www.w3schools.com/python/ref_keyword_raise.asp
"""
# Max time to establish the TCP connection (seconds)
CONNECT_TIMEOUT = 3.0
# Max time to wait for the server reply after sending a request (seconds)
READ_TIMEOUT = 5.0


def address(path):
    addr = path.split(":")
    if len(addr) == 2 and addr[1].isdigit():
        return ((addr[0], int(addr[1])))
    else:
        msg = "{} is not a correct server address.".format(path)
        raise argparse.ArgumentTypeError(msg)


description = """\
Client for a fortune database. It reads a random fortune from the database.\
"""
parser = argparse.ArgumentParser(description=description)
parser.add_argument("-w",
                    "--write",
                    metavar="FORTUNE",
                    dest="fortune",
                    help="Write a new fortune to the database.")
parser.add_argument("-i",
                    "--interactive",
                    action="store_true",
                    dest="interactive",
                    default=False,
                    help="Interactive session with the fortune database.")
parser.add_argument("address",
                    type=address,
                    nargs=1,
                    metavar="addr:port",
                    help="Server address.")
opts = parser.parse_args()
server_address = opts.address[0]

# -----------------------------------------------------------------------------
# Auxiliary classes
# -----------------------------------------------------------------------------


class CommunicationError(Exception):
    pass


class DatabaseProxy(object):
    """Class that simulates the behavior of the database class."""

    def __init__(self, server_address):
        self.address = server_address
        self.server_host, self.server_port = self.address
        self.server_port = int(self.server_port)

    def _call(self, method, args):
        """Send one RPC to server and return the 'result', or raise an exception."""
        import json
        import socket

        # 1) Build request JSON (must be 1 line)
        req_obj = {"method": method, "args": args}
        req_line = json.dumps(req_obj) + "\n"

        try:
            # 2.1) Open TCP connection with a CONNECT timeout
            #    create_connection applies the timeout to the connection establishment phase.
            sock = socket.create_connection(
                (self.server_host, self.server_port), timeout=CONNECT_TIMEOUT)

            # 2.2) Set a READ timeout for subsequent socket operations
            #    This prevents readline() from blocking forever if the server stalls or the network is stuck.
            sock.settimeout(READ_TIMEOUT)

            # 3) Use file-like object for readline()/write()
            f = sock.makefile(mode="rw")

            # 4) Send request
            f.write(req_line)
            f.flush()

            # 5) Read response line
            resp_line = f.readline()
            if not resp_line:
                raise CommunicationError(
                    "No response from server (connection closed)")

            # 6) Parse response JSON
            resp = json.loads(resp_line)

            # 7) Handle success vs error
            if isinstance(resp, dict) and "result" in resp:
                return resp["result"]

            if isinstance(resp, dict) and "error" in resp:
                err = resp["error"]
                if not isinstance(
                        err, dict) or "name" not in err or "args" not in err:
                    raise CommunicationError(
                        "Malformed error object from server")

                name = err["name"]
                eargs = err["args"]

                if not isinstance(name, str) or not isinstance(eargs, list):
                    raise CommunicationError(
                        "Malformed error fields from server")

                # Dynamically create exception class (no eval)
                RemoteExc = type(name, (BaseException, ), {})
                raise RemoteExc(*eargs)

            # If response doesn't match protocol
            raise CommunicationError("Malformed response from server")

        except socket.timeout as e:
            # socket.timeout means connect/read exceeded our limits (prevents infinite hangs)
            raise CommunicationError(f"timeout: {e}")
        except (OSError, ValueError) as e:
            # OSError: socket/connect issues, etc.
            # ValueError: json.loads failed
            raise CommunicationError(str(e))
        finally:
            # Clean up resources safely, even if connect() failed before f/sock were created.
            try:
                if f is not None:
                    f.close()
            except Exception:
                pass
            try:
                if sock is not None:
                    sock.close()
            except Exception:
                pass

    # Public methods

    def read(self):
        #
        # Your code here.
        #
        return self._call("read", [])

    def write(self, fortune):
        #
        # Your code here.
        #
        return self._call("write", [fortune])


# -----------------------------------------------------------------------------
# The main program
# -----------------------------------------------------------------------------

# Create the database object.
db = DatabaseProxy(server_address)

if not opts.interactive:
    # Run in the normal mode.
    if opts.fortune is not None:
        print(db.write(opts.fortune))
    else:
        print(db.read())

else:
    # Run in the interactive mode.
    def menu():
        print("""\
Choose one of the following commands:
    r            ::  read a random fortune from the database,
    w <FORTUNE>  ::  write a new fortune into the database,
    h            ::  print this menu,
    q            ::  exit.\
""")

    command = ""
    menu()
    while command != "q":
        sys.stdout.write("Command> ")
        command = input()
        if command == "r":
            print(db.read())
        elif (len(command) > 1 and command[0] == "w"
              and command[1] in [" ", "\t"]):
            print(db.write(command[2:].strip()))
        elif command == "h":
            menu()
