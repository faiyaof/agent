#!/usr/bin/env python3
"""
测试数据生成器

用于生成示例数据文件，方便测试系统功能
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import os

def generate_sales_data():
    """生成销售数据示例"""
    np.random.seed(42)
    
    # 生成日期范围
    start_date = datetime.now() - timedelta(days=365)
    dates = [start_date + timedelta(days=i) for i in range(365)]
    
    # 生成模拟数据
    data = []
    for i, date in enumerate(dates):
        # 模拟季节性和趋势
        base_sales = 1000 + i * 2  # 上升趋势
        seasonal = 200 * np.sin(2 * np.pi * i / 365) # 年季节性
        weekly = 100 * np.sin(2 * np.pi * i / 7)     # 周季节性
        noise = np.random.normal(0, 50)              # 随机噪声
        
        sales = max(0, base_sales + seasonal + weekly + noise)
        
        # 价格与销量负相关
        price = 50 - (sales - 1000) / 100 + np.random.normal(0, 2)
        price = max(20, price)
        
        # 其他字段
        data.append({
            'date': date.strftime('%Y-%m-%d'),
            'sales': round(sales, 2),
            'price': round(price, 2),
            'temperature': round(20 + 15 * np.sin(2 * np.pi * i / 365) + np.random.normal(0, 3), 1),
            'promotion': np.random.choice([0, 1], p=[0.8, 0.2]),
            'weekday': date.weekday(),
            'month': date.month
        })
    
    df = pd.DataFrame(data)
    return df

def generate_sensor_data():
    """生成传感器数据示例"""
    np.random.seed(123)
    
    # 生成时间序列
    n_points = 1000
    timestamps = pd.date_range('2024-01-01', periods=n_points, freq='H')
    
    data = []
    for i, timestamp in enumerate(timestamps):
        # 温度数据 - 有周期性和趋势
        temp_base = 25 + 5 * np.sin(2 * np.pi * i / 24)  # 日周期
        temp_trend = i * 0.01  # 轻微上升趋势
        temp_noise = np.random.normal(0, 1)
        temperature = temp_base + temp_trend + temp_noise
        
        # 压力数据 - 与温度相关
        pressure = 100 + temperature * 0.5 + np.random.normal(0, 2)
        
        # 湿度数据
        humidity = 60 + 20 * np.sin(2 * np.pi * i / 168) + np.random.normal(0, 3)  # 周周期
        humidity = max(0, min(100, humidity))
        
        # 故障标记 - 极少数异常点
        is_fault = 1 if (temperature > 35 or pressure > 130) and np.random.random() < 0.1 else 0
        
        data.append({
            'timestamp': timestamp.strftime('%Y-%m-%d %H:%M:%S'),
            'temperature': round(temperature, 2),
            'pressure': round(pressure, 2),
            'humidity': round(humidity, 1),
            'vibration': round(np.random.gamma(2, 0.5), 3),
            'is_fault': is_fault
        })
    
    df = pd.DataFrame(data)
    return df

def generate_customer_data():
    """生成客户数据示例"""
    np.random.seed(456)
    
    n_customers = 500
    
    data = []
    for i in range(n_customers):
        age = np.random.randint(18, 80)
        income = np.random.normal(50000, 15000)
        income = max(20000, income)
        
        # 购买金额与收入和年龄相关
        purchase_amount = (income / 1000) * np.random.uniform(0.5, 2.0)
        if age > 50:
            purchase_amount *= 1.2  # 年长客户消费更多
            
        # 客户流失概率
        churn_prob = 0.1 + (age - 40) * 0.001 - (purchase_amount - 50) * 0.002
        churn_prob = max(0, min(1, churn_prob))
        churn = 1 if np.random.random() < churn_prob else 0
        
        data.append({
            'customer_id': f'C{i+1:04d}',
            'age': age,
            'income': round(income, 2),
            'purchase_amount': round(purchase_amount, 2),
            'visits_per_month': np.random.poisson(3) + 1,
            'satisfaction_score': round(np.random.normal(3.5, 0.8), 1),
            'region': np.random.choice(['North', 'South', 'East', 'West']),
            'is_premium': 1 if income > 60000 else 0,
            'churn': churn
        })
    
    df = pd.DataFrame(data)
    return df

def main():
    """生成所有测试数据"""
    print("🔧 生成测试数据文件...")
    
    # 确保uploads目录存在
    os.makedirs('uploads', exist_ok=True)
    
    # 生成销售数据
    print("📈 生成销售数据...")
    sales_df = generate_sales_data()
    sales_df.to_csv('uploads/sales_data.csv', index=False)
    print(f"✅ 生成 sales_data.csv ({len(sales_df)} 行)")
    
    # 生成传感器数据
    print("🌡️ 生成传感器数据...")
    sensor_df = generate_sensor_data()
    sensor_df.to_csv('uploads/sensor_data.csv', index=False)
    print(f"✅ 生成 sensor_data.csv ({len(sensor_df)} 行)")
    
    # 生成客户数据
    print("👥 生成客户数据...")
    customer_df = generate_customer_data()
    customer_df.to_csv('uploads/customer_data.csv', index=False)
    print(f"✅ 生成 customer_data.csv ({len(customer_df)} 行)")
    
    print("\n🎉 测试数据生成完成！")
    print("\n📋 数据文件说明:")
    print("• sales_data.csv - 销售数据，包含日期、销量、价格、温度等")
    print("• sensor_data.csv - 传感器数据，包含温度、压力、湿度等时间序列")
    print("• customer_data.csv - 客户数据，包含年龄、收入、流失标记等")
    print("\n💡 建议的测试查询:")
    print("• '分析sales_data.csv中销量和价格的关系'")
    print("• '对sensor_data.csv的温度数据进行时间序列分析'")
    print("• '训练客户流失预测模型，使用customer_data.csv'")
    print("• '检测sensor_data.csv中的异常值'")

if __name__ == '__main__':
    main()
