# ai: https://chat.deepseek.com/a/chat/s/5ff1a347-1b97-472d-b626-58b769c8478a
import os
import time
import signal
import psutil
import subprocess
import logging
logger = logging.getLogger(__name__)

class SimulateBSController:
    def __init__(self, exe_path=None):
        """
        初始化模拟基站控制器
        
        Args:
            exe_path: SimulateBS.exe的完整路径，如果为None则需要在当前目录查找
        """
        self.exe_path = exe_path or "SimulateBS.exe"
        self.process = None
        
    def start_simulation(self, bs_mac, tag_mac, input_file, repeat_num, dst_ip=None, debug=False):
        """
        启动SimulateBS.exe应用
        
        Args:
            bs_mac: 基站MAC地址，格式如 '4851ab000003'
            tag_mac: 标签MAC地址，格式如 '111111111111'
            input_file: 坐标文件路径，如 'SimulateXYZ.txt'
            repeat_num: 发送重复次数，如 100000
            dst_ip: 引擎所在IP，可选参数
            
        Returns:
            bool: 启动是否成功
        """
        try:
            # 检查文件是否存在
            if not os.path.exists(self.exe_path):
                # print(f"错误: 找不到 {self.exe_path}")
                return False
            
            if not os.path.exists(input_file):
                # print(f"错误: 找不到输入文件 {input_file}")
                logger.error(f"找不到输入文件 {input_file}")
                return False
            
            #！ 构建命令参数列表
            cmd_args = [self.exe_path, bs_mac, tag_mac, input_file, str(repeat_num)]
            
            #！ 如果提供了dst_ip，添加到参数中
            if dst_ip:
                cmd_args.append(dst_ip)
            
            # 获取exe所在目录
            exe_dir = os.path.dirname(self.exe_path) or "."
            
            # print(f"启动模拟基站...")
            # print(f"命令: {' '.join(cmd_args)}")
            # print(f"工作目录: {exe_dir}")
            
            #！ 启动进程 
            if debug: logger.debug(f'cmd_args: {cmd_args}, exe_dir: {exe_dir}')
            self.process = subprocess.Popen(
                cmd_args,
                cwd=exe_dir,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if os.name == 'nt' else 0
            )
            
            # 等待一段时间检查进程是否仍在运行
            time.sleep(1)
            
            #！
            if self.process.poll() is not None:
                # 进程已结束，可能启动失败
                stdout, stderr = self.process.communicate()
                # print(f"进程启动失败:")
                if stdout:
                    # print(f"标准输出: {stdout}")
                    pass
                if stderr:
                    # print(f"错误输出: {stderr}")
                    pass
                return False
            
            # print(f"模拟基站已启动 (PID: {self.process.pid})")
            # print(f"基站MAC: {bs_mac}")
            # print(f"标签MAC: {tag_mac}")
            # print(f"坐标文件: {input_file}")
            # print(f"重复次数: {repeat_num}")
            if dst_ip:
                # print(f"目标IP: {dst_ip}")
                pass
            
            return True
            
        except Exception as e:
            # print(f"启动模拟基站时发生错误: {e}")
            return False
        #
    def stop_simulation(self):
        """
        停止SimulateBS.exe应用
        
        Returns:
            bool: 停止是否成功
        """
        try:
            if self.process and self.process.poll() is None:
                # print(f"正在停止模拟基站 (PID: {self.process.pid})...")
                
                #！
                # Windows系统
                if os.name == 'nt':
                    self.process.send_signal(signal.CTRL_BREAK_EVENT)
                    self.process.terminate()
                # Linux/Mac系统
                else:
                    self.process.terminate()
                
                #！ 等待进程结束
                try:
                    self.process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    # 如果进程没有响应，强制终止
                    self.process.kill()
                
                # print("模拟基站已停止")
                return True
            else:
                # print("模拟基站进程未运行或已停止")
                return False
                
        except Exception as e:
            # print(f"停止模拟基站时发生错误: {e}")
            return False
    
    def is_running(self):
        """
        检查模拟基站是否正在运行
        
        Returns:
            bool: 是否正在运行
        """
        if self.process is None:
            return False
        
        return self.process.poll() is None
        #
    def get_output(self):
        """
        获取进程的输出（如果有）
        
        Returns:
            tuple: (stdout, stderr) 或 (None, None)
        """
        if self.process and self.process.poll() is not None:
            try:
                return self.process.communicate()
            except:
                return None, None
        return None, None

def start_simulate_bs(bs_mac, tag_mac, input_file, repeat_num, dst_ip=None, exe_path=None, debug=False):
    """
    启动SimulateBS.exe的便捷函数
    
    Args:
        bs_mac: 基站MAC地址
        tag_mac: 标签MAC地址
        input_file: 坐标文件路径
        repeat_num: 发送重复次数
        dst_ip: 引擎所在IP，可选
        exe_path: SimulateBS.exe的完整路径
        
    Returns:
        SimulateBSController: 控制器对象
    """
    controller = SimulateBSController(exe_path) #！
    success = controller.start_simulation(bs_mac, tag_mac, input_file, repeat_num, dst_ip, debug) #！
    
    if not success:
        # print("启动失败")
        return None
    
    return controller #！
    #
def stop_simulate_bs(controller):
    """
    停止SimulateBS.exe的便捷函数
    
    Args:
        controller: SimulateBSController对象
        
    Returns:
        bool: 停止是否成功
    """
    if controller is None:
        # print("控制器对象为空")
        return False
    
    return controller.stop_simulation()

def find_and_kill_simulate_bs():
    """
    查找并终止所有名为SimulateBS.exe的进程
    用于异常情况下的清理
    
    Returns:
        int: 终止的进程数量
    """
    killed_count = 0
    
    try:
        for proc in psutil.process_iter(['pid', 'name']): #！
            try:
                if proc.info['name'] and 'SimulateBS' in proc.info['name']: #！
                    # print(f"终止进程: {proc.info['name']} (PID: {proc.info['pid']})")
                    proc.terminate() #！
                    killed_count += 1
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
    except ImportError:
        # print("注意: 需要安装psutil库来使用find_and_kill_simulate_bs函数")
        # print("安装命令: pip install psutil")
        pass
    
    return killed_count

# 使用示例
if __name__ == "__main__":
    # 示例1: 使用便捷函数
    # print("示例1: 使用便捷函数启动和停止")
    controller = start_simulate_bs(
        bs_mac="4851ab000003",
        tag_mac="111111111111",
        input_file="SimulateXYZ.txt",
        repeat_num=100000,
        dst_ip="192.168.2.119",
        exe_path="SimulateBS.exe"  # 如果不提供，默认为"SimulateBS.exe"
    )
    
    if controller:
        # 模拟运行一段时间
        time.sleep(5)
        
        # 停止模拟
        stop_simulate_bs(controller)
    
    # print("\n" + "="*50 + "\n")
    
    # 示例2: 直接使用控制器类
    # print("示例2: 直接使用控制器类")
    sim_controller = SimulateBSController("SimulateBS.exe")
    
    #！
    if sim_controller.start_simulation(
        bs_mac="4851ab000003",
        tag_mac="222222222222",  # 不同的标签MAC
        input_file="SimulateXYZ.txt",
        repeat_num=50000,
        dst_ip="192.168.2.120"
    ):
        # print("模拟基站正在运行...")
        
        # 检查运行状态
        time.sleep(3)
        if sim_controller.is_running():
            # print("模拟基站仍在运行")
            pass
        
        #！ 停止
        sim_controller.stop_simulation()
    
    # 清理所有SimulateBS进程（如果有残留）
    killed = find_and_kill_simulate_bs()
    if killed > 0:
        # print(f"清理了 {killed} 个残留的SimulateBS进程")
        pass
