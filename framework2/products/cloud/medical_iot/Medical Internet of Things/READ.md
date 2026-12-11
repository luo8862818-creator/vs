Medical Internet of Things (16) 医疗物联网
Data Interfaces (6)  数据接口
GET Fetch Alert Events  获取告警事件
GET Clear Alert Events  清除告警事件
GET Fetch Personnel Monitoring Data  获取人员监测数据
GET Fetch Historical Monitoring Data  获取历史监测数据
POST Export Personnel Monitoring Data (type:1-...)  导出人员检测数据   
POST Add New Personnel Monitoring Data  新增人员检测数据    
Common Interfaces (10) 通用接口
GET Fetch Basic Personnel Information    获取人员基础信息
GET Fetch Monitoring Indicators   获取监测指标
POST Edit Monitoring Indicators   编辑监测指标
POST Upload Historical Reports    上传历史报告   
GET Fetch Historical Reports      获取历史报告
POST Upload Task Reports          上传任务报告  
GET Fetch Task Reports            获取任务报告
GET Fetch Settings - (0-Real-time, 1-Check...)   获取设置   
GET Edit Settings - (0-Real-time, 1-Check...)    编辑设置   
GET Delete Historical Reports or Tasks    删除历史报告或任务  


          

pip install -r requirements.txt
python run_all.py
