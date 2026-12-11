import os

# 文件夹路径（程序放在目标文件夹里就不用改）
folder_path = r"D:\My_test\BCG血压算法库\血压采集\b\zl\selected_with_gain\silent"

# 遍历所有文件
for filename in os.listdir(folder_path):
    # 只处理txt文件
    if filename.endswith(".txt"):
        file_path = os.path.join(folder_path, filename)
        
        processed_lines = []
        with open(file_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                
                # 分割两列 → 直接转整数 int
                col1, col2 = line.split()
                num1 = int(col1)  # 整数
                num2 = int(col2)  # 整数
                
                # 第一列 ×3
                new_num1 = num1 * 3
                
                # 保存为整数格式，不带小数点
                processed_lines.append(f"{new_num1} {num2}")
        
        # 生成新文件名：原名_processed.txt
        name_without_ext = os.path.splitext(filename)[0]
        new_filename = f"{name_without_ext}_processed.txt"
        new_file_path = os.path.join(folder_path, new_filename)
        
        # 写入新文件
        with open(new_file_path, "w", encoding="utf-8") as f:
            f.write("\n".join(processed_lines))

print("所有 txt 已处理完成（纯整数格式）！")