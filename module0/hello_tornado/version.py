#!/usr/bin/env python
"""
This script displays the version of Tornado installed in the environment.
"""

import tornado

def main():
    print(f"Tornado version: {tornado.version}")

if __name__ == "__main__":
    main()