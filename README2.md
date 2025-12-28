# ASCII Art Project

This project prints a string as ASCII-art using different banners.
It also supports optional features like align, output to file, reverse from file, and colors.

## Usage

### Basic
```bash
python3 main.py "Hello"
python3 main.py "Hello" standard
python3 main.py $'Hello\nThere' shadow
python3 main.py "Hello" standard
python3 main.py "Hello" thinkertoy
python3 main.py --output=out.txt "Hello" standard
python3 main.py --reverse=out.txt
python3 main.py --reverse=not_exist.txt
python3 main.py --align=center "Hello There!" shadow
python3 main.py --color=orange GuYs "HeY GuYs"


