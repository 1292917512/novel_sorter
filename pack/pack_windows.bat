pyside6-rcc ../resources/resources.qrc -o ../resources_icon.py
pyinstaller --onefile --windowed --clean --name NovelTools -i ../resources/app.ico ../novel_sorter.py --upx-dir=upx --distpath=../bulid/dist
