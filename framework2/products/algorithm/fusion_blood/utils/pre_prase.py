import os

def process_txt_files(folder_path):
    """
    处理指定文件夹下的所有txt文件：
    1. 仅保留每一行的第一列数据
    2. 将文件名中的"gain1-"改为"selected_"
    """
    # 检查文件夹是否存在
    if not os.path.exists(folder_path):
        print(f"错误：文件夹 '{folder_path}' 不存在")
        return
    
    # 遍历文件夹中的所有文件
    for filename in os.listdir(folder_path):
        # 只处理txt文件
        if filename.endswith('.txt'):
            # 构建完整的文件路径
            old_filepath = os.path.join(folder_path, filename)
            
            # 跳过目录，只处理文件
            if not os.path.isfile(old_filepath):
                continue
            
            # 生成新的文件名
            new_filename = filename.replace("gain1-", "selected_")
            new_filepath = os.path.join(folder_path, new_filename)
            
            try:
                # 读取文件并处理内容
                with open(old_filepath, 'r', encoding='utf-8') as old_file:
                    lines = old_file.readlines()
                
                # 处理每一行，只保留第一列
                processed_lines = []
                for line in lines:
                    # 分割行并取第一列
                    parts = line.strip().split()
                    if parts:  # 确保行不为空
                        processed_lines.append(parts[0] + '\n')
                
                # 写入处理后的内容到新文件
                with open(new_filepath, 'w', encoding='utf-8') as new_file:
                    new_file.writelines(processed_lines)
                
                # 如果文件名有变化，删除原文件
                if old_filepath != new_filepath:
                    os.remove(old_filepath)
                    print(f"已处理并更名：{filename} -> {new_filename}")
                else:
                    print(f"已处理：{filename}")
            
            except Exception as e:
                print(f"处理文件 {filename} 时出错：{str(e)}")

if __name__ == "__main__":
    # 请在这里替换为您要处理的文件夹路径
    target_folder = r"C:\Users\朱莉\Desktop\血压采集\a\selected_with_gain"  # 示例路径，可修改为实际路径
    
    # 调用函数处理文件
    process_txt_files(target_folder)
    print("处理完成！")
