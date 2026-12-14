#!/usr/bin/env python

import sys

from setuptools import setup, find_packages

if not sys.version_info[0] == 3:
    print("only python3 supported!")
    sys.exit(1)

setup(
    name="refactoringSHARK",
    version="1.0.0",
    author="Lukas Schulte",
    description="Collect refactorings with RefactoringMiner",
    install_requires=[
        "mongoengine",
        "pymongo",
        "pycoshark @ git+https://github.com/smartshark/pycoSHARK.git@2.0.2",
    ],
    url="https://github.com/smartshark/refactoringSHARK",
    packages=find_packages(),
    test_suite="tests",
    zip_safe=False,
    include_package_data=True,
    classifiers=[
        "Programming Language :: Python :: 3",
        "Development Status :: 3 - Alpha",
        "Environment :: Console",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: Apache Software License",
        "Operating System :: POSIX :: Linux",
        "Topic :: Software Development :: Libraries :: Python Modules",
    ],
)
