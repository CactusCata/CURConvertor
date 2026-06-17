# CURConvertor
This application convert a png to a cursor file.

## Install
```bash
pip install -r requirements.txt
```

## Run

You can convert a png with command `python curWritter.py <file.png>`
You can convert a directory with `python curWritter.py --batch <input_dir> [output_dir]`
Use `--ext .ext` to choose which files are processed in ``--batch`` mode, for example `--ext .png`
If `output_dir` is omitted, batch output is written next to the input files
You also can lookup a cur with the command `python curReader.py <file.cur>`
