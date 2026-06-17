import argparse
from pathlib import Path
import sys

import cv2 as cv
import numpy as np

import curFileUtils
from curFileUtils import write


def generatePresenceData(size, matrix):
    presenceData = []
    bytesArraySize = size * size // 8
    if size == 48:
        bytes_7 = int(matrix[0][0][0])
        bytes_8 = int(matrix[0][0][3])
        i = 0
        while i < bytesArraySize:
            for j in range(6):
                res = (1 << 8) - 1
                for k in range(8):
                    if matrix[(i * 8 + k) // size][(i * 8 + k) % size].tolist() != [0, 0, 0, 0]:
                        res -= 1 << (7 - k)
                i += 1
                presenceData.append(res)
            presenceData.append(bytes_7)
            presenceData.append(bytes_8)
    else:
        i = 0
        while i < bytesArraySize:
            res = (1 << 8) - 1
            for k in range(8):
                if matrix[((i * 8) + k) // size][((i * 8) + k) % size].tolist() != [0, 0, 0, 0]:
                    res -= 1 << (7 - k)
            presenceData.append(res)
            i += 1

    return presenceData


def build_cursor_output(image_path, output_path):
    curFileUtils.loadFile(str(image_path), "rb")
    curFileUtils.unloadFile()

    if not curFileUtils.isLoaded():
        print(f"Error: the file '{image_path}' could not be loaded")
        return False

    fileInput = cv.imread(str(image_path), cv.IMREAD_UNCHANGED)
    if fileInput is None:
        print(f"Error: unable to read image '{image_path}'")
        return False

    fileInput = np.rot90(cv.flip(fileInput, 1), k=2)

    img128 = cv.resize(fileInput, (128, 128), interpolation=cv.INTER_CUBIC)
    img96 = cv.resize(fileInput, (96, 96), interpolation=cv.INTER_CUBIC)
    img64 = cv.resize(fileInput, (64, 64), interpolation=cv.INTER_CUBIC)
    img48 = cv.resize(fileInput, (48, 48), interpolation=cv.INTER_CUBIC)
    img32 = cv.resize(fileInput, (32, 32), interpolation=cv.INTER_CUBIC)

    imagesPNGIn = [img128, img96, img64, img48, img32]
    imagesUnknowSupSize = [2048, 1152, 512, 384, 128]
    imageSize = {32: 3200, 48: 8576, 64: 15872, 96: 36992, 128: 66560}

    curFileUtils.loadFile(str(output_path), "wb")

    write(2, 0)
    write(2, 2)
    write(2, len(imagesPNGIn))

    imageOffset = 6 + (16 * len(imagesPNGIn))

    for i in range(len(imagesPNGIn)):
        imagePNG = imagesPNGIn[i]
        imageWidth = len(imagePNG)
        imageHeight = len(imagePNG[0])
        imageSizeInBytes = imageWidth * imageHeight * 4 + 40 + imagesUnknowSupSize[i]
        write(1, imageWidth)
        write(1, imageHeight)
        write(1, 0)
        write(1, 0)
        write(2, 0)
        write(2, 0)
        write(4, imageSizeInBytes)
        write(4, imageOffset)
        imageOffset += imageSizeInBytes

    for i in range(len(imagesPNGIn)):
        imagePNG = imagesPNGIn[i]
        imageWidth = len(imagePNG)
        imageHeight = len(imagePNG[0])

        write(4, 40)
        write(4, imageWidth)
        write(4, imageHeight * 2)
        write(2, 1)
        write(2, 32)
        write(4, 0)
        write(4, imageSize[imageWidth])
        write(4, 0)
        write(4, 0)
        write(4, 0)
        write(4, 0)

        for x in range(imageWidth):
            for y in range(imageHeight):
                for d in range(4):
                    write(1, int(imagePNG[x][y][d]))
        print(f"Image data written: {imageWidth * imageHeight * 4} bytes")

        presenceData = generatePresenceData(imageWidth, imagePNG)
        for x in presenceData:
            write(1, x)
        print(f"Presence data written: {len(presenceData)} bytes")

    curFileUtils.unloadFile()
    return True


def collect_batch_inputs(input_dir, ext_filter):
    normalized_ext = ext_filter.lower()
    if not normalized_ext.startswith("."):
        normalized_ext = "." + normalized_ext

    return sorted(
        path for path in Path(input_dir).iterdir()
        if path.is_file() and path.suffix.lower() == normalized_ext
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Convert PNG images to CUR cursor files.")
    parser.add_argument("input", help="Input PNG file or input directory")
    parser.add_argument("output", nargs="?", help="Output CUR file or output directory")
    parser.add_argument("--batch", action="store_true", help="Process all matching files in a directory")
    parser.add_argument("--ext", default=".png", help="File extension to include in batch mode, for example .png")
    args = parser.parse_args()

    if args.batch:
        input_dir = Path(args.input)
        if not input_dir.is_dir():
            print(f"Error: '{input_dir}' is not a directory")
            sys.exit(1)

        output_dir = Path(args.output) if args.output else input_dir
        output_dir.mkdir(parents=True, exist_ok=True)

        inputs = collect_batch_inputs(input_dir, args.ext)
        if not inputs:
            print(f"No files with extension '{args.ext}' were found in '{input_dir}'")
            sys.exit(1)

        for image_path in inputs:
            output_path = output_dir / f"{image_path.stem}.cur"
            print(f"Converting '{image_path.name}' to '{output_path.name}'")
            if not build_cursor_output(image_path, output_path):
                sys.exit(1)
    else:
        input_path = Path(args.input)
        if not input_path.is_file():
            print(f"Error: '{input_path}' is not a file")
            sys.exit(1)

        output_path = Path(args.output) if args.output else Path("out.cur")
        print(f"Converting '{input_path}' to '{output_path}'")
        if not build_cursor_output(input_path, output_path):
            sys.exit(1)
