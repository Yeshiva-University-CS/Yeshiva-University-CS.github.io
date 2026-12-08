#! /bin/bash

./demo_script.sh | tee output.log

find ./logs -type f -name "*.lck" -exec rm -f {} \;