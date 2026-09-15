#!/bin/bash

current=`pwd`
mkdir -p /tmp/refactoringSHARK/
cp -R ../refactoringSHARK /tmp/refactoringSHARK
cp -R ../tests /tmp/refactoringSHARK
cp ../smartshark_plugin.py /tmp/refactoringSHARK
cp ../setup.py /tmp/refactoringSHARK
cp ../requirements.txt /tmp/refactoringSHARK
cp * /tmp/refactoringSHARK
cd /tmp/refactoringSHARK/

tar -cvf "$current/refactoringSHARK_plugin.tar" --exclude=*.tar --exclude=build_plugin.sh *
