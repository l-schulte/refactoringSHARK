#!/bin/sh
PLUGIN_PATH=$1

COMMAND="python3 ${PLUGIN_PATH}/smartshark_plugin.py --path ${2} --revision ${3} --url ${4} --project-name ${5} --db-hostname ${6} --db-port ${7} --db-database ${8}"

if [ ! -z ${9+x} ] && [ ${9} != "None" ]; then
	COMMAND="$COMMAND --db-user ${9}"
fi

if [ ! -z ${10+x} ] && [ ${10} != "None" ]; then
	COMMAND="$COMMAND --db-password ${10}"
fi

if [ ! -z ${11+x} ] && [ ${11} != "None" ]; then
	COMMAND="$COMMAND --db-authentication ${11}"
fi

if [ ! -z ${12+x} ] && [ ${12} != "None" ]; then
	COMMAND="$COMMAND --ssl"
fi

if [ ! -z ${13+x} ] && [ ${13} != "None" ]; then
	COMMAND="$COMMAND --log-level ${13}"
fi

$COMMAND
