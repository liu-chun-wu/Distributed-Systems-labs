# -----------------------------------------------------------------------------
# Distributed Systems (TDDD25)
# -----------------------------------------------------------------------------
# Author: Sergiu Rafiliu (sergiu.rafiliu@liu.se)
# Modified: 24 July 2013
#
# Copyright 2012 Linkoping University
# -----------------------------------------------------------------------------
"""Implementation of a simple database class."""

import random
"""
References:
https://www.w3schools.com/python/python_file_handling.asp
https://www.w3schools.com/python/python_file_open.asp
https://www.w3schools.com/python/python_file_write.asp
https://www.w3schools.com/python/python_strings_methods.asp
"""


class Database(object):
    """Class containing a database implementation."""

    def __init__(self, db_file):
        if not db_file:
            raise ValueError("db_file must be a non-empty path")
        self.db_file = db_file
        self.rand = random.Random()
        self.rand.seed()
        #
        # Your code here.
        #

        # Load fortunes from file.
        with open(self.db_file, "r", encoding="utf-8",
                  errors="replace") as f:
            raw = f.read()

        # Each fortune is separated by a line containing only '%'
        parts = raw.split("\n%\n")

        # Remove whitespace and newlines, and ignore empty fortunes
        self.fortunes = []
        for p in parts:
            if p.strip():
                self.fortunes.append(p.strip("\n"))

    def read(self):
        """Read a random location in the database."""
        #
        # Your code here.
        #

        # If the database is empty, raise an exception. Otherwise, return a random fortune.
        if not self.fortunes:
            raise LookupError("fortune database is empty")
        else:
            return self.rand.choice(self.fortunes)

    def write(self, fortune):
        """Write a new fortune to the database."""
        #
        # Your code here.
        #

        # Remove leading and trailing whitespace, and ignore empty fortunes.
        fortune = (fortune or "").strip()
        if not fortune:
            raise ValueError("fortune must be a non-empty string")

        # Append the new fortune to array of fortunes in memory
        self.fortunes.append(fortune)

        # Write the new fortune to the file (can auto close the file after writing)
        with open(self.db_file, "a", encoding="utf-8") as f:
            # Remove redundant newlines in input
            f.write(fortune.rstrip("\n"))
            f.write("\n%\n")
