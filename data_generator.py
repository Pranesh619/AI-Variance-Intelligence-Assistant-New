import pandas as pd
import numpy as np
import random
import os
from datetime import datetime, timedelta

np.random.seed(42)

def generate_variance_data():
    plants = {
        'Plant A - Mumbai':  {'bias': 0.02},
        'Plant B - Chennai': {'bias': 0.12},
        'Plant C - Pune':    {'bias': 0.05}
    }
    products = ['Product X', 'Product Y', 'Product Z']
    tolerances = {
        'Material': 5.0,
        'Labor':    3.0,
        'Overhead': 8.0,
        'Total':    10.0
    }
    records = []
    batch_counter = 1000
    start_date = datetime.now() - timedelta(days=180)

    for month_offset in range(6):
        current_date = start_date + timedelta(days=month_offset * 30)
        period = current_date.strftime('%b %Y')
        for plant_name, plant_config in plants.items():
            for product in products:
                num_batches = random.randint(3, 5)
                for batch_num in range(num_batches):
                    batch_id = f"PO-2024-{batch_counter:04d}"
                    batch_counter += 1
                    bias = plant_config['bias']
                    planned_material = random.uniform(40000, 80000)
                    planned_labor    = random.uniform(15000, 30000)
                    planned_overhead = random.uniform(10000, 25000)
                    planned_total    = planned_material + planned_labor + planned_overhead
                    mat_var  = np.random.normal(bias, 0.04)
                    lab_var  = np.random.normal(bias, 0.025)
                    ovh_var  = np.random.normal(bias, 0.05)
                    actual_material = planned_material * (1 + mat_var)
                    actual_labor    = planned_labor    * (1 + lab_var)
                    actual_overhead = planned_overhead * (1 + ovh_var)
                    actual_total    = actual_material + actual_labor + actual_overhead
                    mat_var_amt  = actual_material - planned_material
                    lab_var_amt  = actual_labor    - planned_labor
                    ovh_var_amt  = actual_overhead - planned_overhead
                    total_var_amt = actual_total  - planned_total
                    mat_var_pct   = (mat_var_amt  / planned_material)  * 100
                    lab_var_pct   = (lab_var_amt  / planned_labor)     * 100
                    ovh_var_pct   = (ovh_var_amt  / planned_overhead)  * 100
                    total_var_pct = (total_var_amt / planned_total)    * 100

                    def get_status(v, t):
                        if abs(v) > t:           return 'CRITICAL'
                        elif abs(v) > t * 0.75:  return 'WARNING'
                        else:                     return 'NORMAL'

                    root_causes = {
                        'Material': ['Emergency procurement','Price increase','Excess scrap','Wrong grade'],
                        'Labor':    ['Overtime hours','Machine downtime','Skill mismatch','Absenteeism'],
                        'Overhead': ['Unplanned maintenance','Low utilization','Energy spike','Extra inspections']
                    }

                    def get_cause(vtype, vp, tol):
                        if abs(vp) > tol:
                            return random.choice(root_causes[vtype])
                        return 'Within acceptable range'

                    record = {
                        'Batch_ID':         batch_id,
                        'Period':           period,
                        'Date':             (current_date + timedelta(days=random.randint(0,28))).strftime('%Y-%m-%d'),
                        'Plant':            plant_name,
                        'Product':          product,
                        'Planned_Material': round(planned_material, 2),
                        'Planned_Labor':    round(planned_labor,    2),
                        'Planned_Overhead': round(planned_overhead, 2),
                        'Planned_Total':    round(planned_total,    2),
                        'Actual_Material':  round(actual_material,  2),
                        'Actual_Labor':     round(actual_labor,     2),
                        'Actual_Overhead':  round(actual_overhead,  2),
                        'Actual_Total':     round(actual_total,     2),
                        'Mat_Var_Amount':   round(mat_var_amt,      2),
                        'Lab_Var_Amount':   round(lab_var_amt,      2),
                        'Ovh_Var_Amount':   round(ovh_var_amt,      2),
                        'Total_Var_Amount': round(total_var_amt,    2),
                        'Mat_Var_Pct':      round(mat_var_pct,      2),
                        'Lab_Var_Pct':      round(lab_var_pct,      2),
                        'Ovh_Var_Pct':      round(ovh_var_pct,      2),
                        'Total_Var_Pct':    round(total_var_pct,    2),
                        'Mat_Status':       get_status(mat_var_pct,   tolerances['Material']),
                        'Lab_Status':       get_status(lab_var_pct,   tolerances['Labor']),
                        'Ovh_Status':       get_status(ovh_var_pct,   tolerances['Overhead']),
                        'Total_Status':     get_status(total_var_pct, tolerances['Total']),
                        'Mat_Root_Cause':   get_cause('Material', mat_var_pct,   tolerances['Material']),
                        'Lab_Root_Cause':   get_cause('Labor',    lab_var_pct,   tolerances['Labor']),
                        'Ovh_Root_Cause':   get_cause('Overhead', ovh_var_pct,   tolerances['Overhead']),
                        'Mat_Responsible':  'Rajesh Kumar',
                        'Mat_Email':        'rajesh.kumar@abcmfg.com',
                        'Lab_Responsible':  'Priya Sharma',
                        'Lab_Email':        'priya.sharma@abcmfg.com',
                        'Ovh_Responsible':  'Amit Patel',
                        'Ovh_Email':        'amit.patel@abcmfg.com',
                    }
                    records.append(record)

    os.makedirs('data', exist_ok=True)
    df = pd.DataFrame(records)
    df.to_csv('data/variance_data.csv', index=False)
    print(f"✅ Generated {len(df)} records successfully!")
    print(f"📊 Critical: {len(df[df['Total_Status']=='CRITICAL'])}")
    print(f"⚠️  Warning:  {len(df[df['Total_Status']=='WARNING'])}")
    print(f"✅ Normal:    {len(df[df['Total_Status']=='NORMAL'])}")
    return df

if __name__ == "__main__":
    generate_variance_data()
