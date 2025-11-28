from PIL import Image

try:
    # 尝试打开asphalt.png文件
    img = Image.open('media/asphalt.png')
    print('asphalt.png is a valid PNG file')
    print('Format:', img.format)
    print('Size:', img.size)
    print('Mode:', img.mode)
except Exception as e:
    print('Error opening asphalt.png:', e)

# 同样验证ice.png文件
try:
    img = Image.open('media/ice.png')
    print('ice.png is a valid PNG file')
    print('Format:', img.format)
    print('Size:', img.size)
    print('Mode:', img.mode)
except Exception as e:
    print('Error opening ice.png:', e)