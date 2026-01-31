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


class Database(object):
    """Class containing a database implementation."""

    def __init__(self, db_file):

        self.db_file = db_file
        self.rand = random.Random()
        self.rand.seed()

        with open(self.db_file, "r", encoding="utf-8") as f:
            content = f.read()

        if not content:
            self.fortunes = []
        else:
            self.fortunes = [
                f for f in content.split("\n%\n") if f.strip() != ""
            ]

    def read(self):
        """Read a random fortune from the database."""
        if not self.fortunes:
            return None
        return self.rand.choice(self.fortunes)

    def write(self, fortune):
        """Write a new fortune to the database."""
        if fortune is None:
            return

        fortune = str(fortune).strip("\n")
        if fortune.strip() == "":
            return None

        self.fortunes.append(fortune)
        with open(self.db_file, "a", encoding="utf-8") as f:
            f.write(fortune + "\n%\n")
