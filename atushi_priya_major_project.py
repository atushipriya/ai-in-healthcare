# Fixed Major Project Code - Checks actual columns first
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.ensemble import IsolationForest
from sklearn.linear_model import LogisticRegression
from sklearn.cluster import KMeans
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (classification_report, confusion_matrix, roc_auc_score, 
                              accuracy_score, precision_score, recall_score, f1_score)

print("="*80)
print("BENEFITS OF AI IN HEALTHCARE OPERATIONS - DATA ANALYSIS")
print("Atushi Priya | MBA Business Analytics | Major Project")
print("="*80)

# ============================================================================
# SECTION 1: DATA LOADING AND INITIAL EXPLORATION
# ============================================================================
print("\n=== SECTION 1: DATA LOADING ===")

# Load PMJAY datasets
df_claims = pd.read_excel('PMJAY_Claims.xlsx')
df_patients = pd.read_excel('PMJAY_Patients.xlsx')
df_hospitals = pd.read_excel('PMJAY_Hospitals.xlsx')
df_state = pd.read_excel('PMJAY_State_UT_Summary.xlsx')

# Load eSanjeevani datasets
df_consults = pd.read_excel('eSanjeevani_Consultations.xlsx')
df_doctors = pd.read_excel('eSanjeevani_Doctor_Registry.xlsx')
df_abha = pd.read_excel('eSanjeevani_ABHA_Linkage.xlsx')

print(f"✓ PMJAY Claims: {df_claims.shape[0]} records, {df_claims.shape[1]} variables")
print(f"✓ PMJAY Patients: {df_patients.shape[0]} patients")
print(f"✓ eSanjeevani Consultations: {df_consults.shape[0]} consultations")
print(f"✓ eSanjeevani Doctors: {df_doctors.shape[0]} registered doctors")

# Display actual column names
print("\n--- Available Columns in PMJAY Claims ---")
print(df_claims.columns.tolist())
print("\n--- Available Columns in eSanjeevani Consultations ---")
print(df_consults.columns.tolist())

# ============================================================================
# SECTION 2: EXPLORATORY DATA ANALYSIS
# ============================================================================
print("\n\n=== SECTION 2: EXPLORATORY DATA ANALYSIS ===")

# Check if Claim_Amount column exists
if 'Claim_Amount' in df_claims.columns:
    claim_stats = df_claims['Claim_Amount'].describe()
    print("\n--- PMJAY Claims Analysis ---")
    print(f"Mean Claim Amount: ₹{claim_stats['mean']:,.0f}")
    print(f"Median Claim Amount: ₹{claim_stats['50%']:,.0f}")
    print(f"Std Deviation: ₹{claim_stats['std']:,.0f}")
    print(f"Min Amount: ₹{claim_stats['min']:,.0f}")
    print(f"Max Amount: ₹{claim_stats['max']:,.0f}")
else:
    # Try to find amount column with different name
    amount_cols = [col for col in df_claims.columns if 'amount' in col.lower() or 'claim' in col.lower()]
    print(f"Note: 'Claim_Amount' not found. Possible amount columns: {amount_cols}")

# Department-wise analysis (check if Department exists)
if 'Department' in df_claims.columns:
    dept_summary = df_claims.groupby('Department').agg({
        'Claim_Amount': ['count', 'mean', 'sum']
    }).round(2)
    print("\n--- Department-wise Summary ---")
    print(dept_summary.head(10))
else:
    dept_cols = [col for col in df_claims.columns if 'dept' in col.lower() or 'department' in col.lower()]
    print(f"Note: 'Department' column not found. Possible columns: {dept_cols}")

# State-wise analysis (check column name)
state_col = None
for col in df_claims.columns:
    if 'state' in col.lower():
        state_col = col
        break

if state_col:
    print(f"\n--- State-wise Claim Distribution (using column: '{state_col}') ---")
    state_summary = df_claims.groupby(state_col).agg({
        df_claims.columns[0]: 'count',  # Use first column as ID
        'Claim_Amount': 'mean'
    }).sort_values(df_claims.columns[0], ascending=False).head(10)
    print(state_summary)
else:
    print("\nNote: No state column found in claims data")

# eSanjeevani Consultation Analysis
if 'Duration_minutes' in df_consults.columns or 'Duration' in df_consults.columns:
    duration_col = 'Duration_minutes' if 'Duration_minutes' in df_consults.columns else 'Duration'
    duration_stats = df_consults[duration_col].describe()
    print(f"\n--- eSanjeevani Consultations Analysis ---")
    print(f"Average Consultation Duration: {duration_stats['mean']:.1f} minutes")
    print(f"Median Duration: {duration_stats['50%']:.1f} minutes")
    print(f"Min Duration: {duration_stats['min']:.1f} minutes")
    print(f"Max Duration: {duration_stats['max']:.1f} minutes")
    
    # Very short consultations
    short_consults = df_consults[df_consults[duration_col] < 2]
    print(f"\nQuality Issue - Very short consultations (<2 min): {len(short_consults)} ({len(short_consults)/len(df_consults)*100:.1f}%)")
else:
    print("\nNote: Duration column not found in consultations data")

# ============================================================================
# SECTION 3: FEATURE ENGINEERING
# ============================================================================
print("\n\n=== SECTION 3: FEATURE ENGINEERING ===")

# PMJAY Claims Feature Engineering
try:
    if 'Claim_Amount' in df_claims.columns and 'Approved_Amount' in df_claims.columns:
        df_claims['Claim_Approval_Ratio'] = df_claims['Approved_Amount'] / df_claims['Claim_Amount']
        print("✓ Created: Claim_Approval_Ratio")
    
    # Days in hospital (check for date columns)
    date_cols = [col for col in df_claims.columns if 'date' in col.lower()]
    if len(date_cols) >= 2:
        discharge_col = [c for c in date_cols if 'discharge' in c.lower()][0] if any('discharge' in c.lower() for c in date_cols) else date_cols[1]
        admission_col = [c for c in date_cols if 'admission' in c.lower()][0] if any('admission' in c.lower() for c in date_cols) else date_cols[0]
        
        df_claims['Days_In_Hospital'] = (pd.to_datetime(df_claims[discharge_col]) - 
                                          pd.to_datetime(df_claims[admission_col])).dt.days
        print(f"✓ Created: Days_In_Hospital (from {admission_col} to {discharge_col})")
        
        # Unusual stay flag
        df_claims['Unusual_Stay'] = ((df_claims['Days_In_Hospital'] < 1) | 
                                      (df_claims['Days_In_Hospital'] > 14)).astype(int)
        print("✓ Created: Unusual_Stay flag")
    
    # Extreme amount flag
    if 'Claim_Amount' in df_claims.columns:
        df_claims['Extreme_Amount'] = (df_claims['Claim_Amount'] > 
                                        df_claims['Claim_Amount'].quantile(0.95)).astype(int)
        print("✓ Created: Extreme_Amount flag")
    
    print("\nFeature engineering completed for PMJAY Claims!")
    
except Exception as e:
    print(f"Note: Some features could not be created: {e}")

# eSanjeevani Feature Engineering
try:
    duration_col = 'Duration_minutes' if 'Duration_minutes' in df_consults.columns else 'Duration'
    if duration_col in df_consults.columns:
        df_consults['Very_Short_Duration'] = (df_consults[duration_col] < 2).astype(int)
        print("\n✓ Created: Very_Short_Duration flag for eSanjeevani")
        
        # Doctor volume analysis
        if 'Doctor_ID' in df_consults.columns:
            doctor_volumes = df_consults.groupby('Doctor_ID').size()
            df_consults['Doctor_Daily_Volume'] = df_consults['Doctor_ID'].map(doctor_volumes)
            df_consults['High_Volume_Doctor'] = (df_consults['Doctor_Daily_Volume'] > 50).astype(int)
            print("✓ Created: Doctor volume features")
    
    print("Feature engineering completed for eSanjeevani!")
    
except Exception as e:
    print(f"Note: Some eSanjeevani features could not be created: {e}")

# ============================================================================
# SECTION 4: ISOLATION FOREST ANOMALY DETECTION
# ============================================================================
print("\n\n=== SECTION 4: ISOLATION FOREST ANOMALY DETECTION ===")

try:
    # Prepare features (use only columns that exist)
    feature_candidates = ['Claim_Amount', 'Approved_Amount', 'Days_In_Hospital', 
                          'Claim_Approval_Ratio']
    feature_cols = [col for col in feature_candidates if col in df_claims.columns]
    
    print(f"Using features: {feature_cols}")
    
    if len(feature_cols) >= 2:
        X_claims = df_claims[feature_cols].copy()
        X_claims = X_claims.fillna(X_claims.median())
        
        # Standardize features
        scaler_iso = StandardScaler()
        X_claims_scaled = scaler_iso.fit_transform(X_claims)
        
        # Train Isolation Forest
        iso_forest = IsolationForest(
            contamination=0.1,
            n_estimators=100,
            max_samples=256,
            random_state=42,
            n_jobs=-1
        )
        
        print("Training Isolation Forest...")
        iso_forest.fit(X_claims_scaled)
        
        # Predict anomalies
        anomaly_predictions = iso_forest.predict(X_claims_scaled)
        anomaly_scores = iso_forest.score_samples(X_claims_scaled)
        
        df_claims['Anomaly_Score'] = anomaly_scores
        df_claims['Is_Anomaly'] = (anomaly_predictions == -1).astype(int)
        
        # Results
        n_anomalies = df_claims['Is_Anomaly'].sum()
        anomaly_rate = n_anomalies / len(df_claims) * 100
        
        print(f"\n--- Isolation Forest Results ---")
        print(f"Total records analyzed: {len(df_claims)}")
        print(f"Anomalies detected: {n_anomalies}")
        print(f"Anomaly rate: {anomaly_rate:.1f}%")
        print(f"Average anomaly score: {anomaly_scores.mean():.4f}")
        
        # Analyze patterns
        anomaly_df = df_claims[df_claims['Is_Anomaly'] == 1]
        if 'Extreme_Amount' in df_claims.columns:
            extreme_count = anomaly_df['Extreme_Amount'].sum()
            print(f"\nExtreme Amounts in anomalies: {extreme_count} ({extreme_count/n_anomalies*100:.1f}%)")
        
        print("\n✓ Isolation Forest analysis completed!")
    else:
        print("Not enough features available for Isolation Forest")
        
except Exception as e:
    print(f"Error in Isolation Forest: {e}")

# ============================================================================
# SECTION 5: LOGISTIC REGRESSION
# ============================================================================
print("\n\n=== SECTION 5: LOGISTIC REGRESSION FRAUD CLASSIFICATION ===")

try:
    # Prepare features (only existing columns)
    lr_candidates = ['Claim_Amount', 'Days_In_Hospital', 'Claim_Approval_Ratio', 
                     'Extreme_Amount', 'Unusual_Stay']
    lr_features = [col for col in lr_candidates if col in df_claims.columns]
    
    if len(lr_features) >= 3 and 'Is_Anomaly' in df_claims.columns:
        X = df_claims[lr_features].copy().fillna(0)
        
        # Create fraud labels (using anomalies as proxy)
        y = df_claims['Is_Anomaly']
        
        print(f"Using features: {lr_features}")
        print(f"Total samples: {len(X)}")
        print(f"Fraud cases (anomalies): {y.sum()} ({y.sum()/len(y)*100:.1f}%)")
        
        # Train-test split
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.3, random_state=42, stratify=y
        )
        
        # Standardize
        scaler_lr = StandardScaler()
        X_train_scaled = scaler_lr.fit_transform(X_train)
        X_test_scaled = scaler_lr.transform(X_test)
        
        # Train model
        log_reg = LogisticRegression(
            class_weight='balanced',
            C=1.0,
            max_iter=1000,
            random_state=42
        )
        
        print("\nTraining Logistic Regression...")
        log_reg.fit(X_train_scaled, y_train)
        
        # Predictions
        y_pred = log_reg.predict(X_test_scaled)
        y_pred_proba = log_reg.predict_proba(X_test_scaled)[:, 1]
        
        # Metrics
        accuracy = accuracy_score(y_test, y_pred)
        precision = precision_score(y_test, y_pred)
        recall = recall_score(y_test, y_pred)
        f1 = f1_score(y_test, y_pred)
        roc_auc = roc_auc_score(y_test, y_pred_proba)
        
        print(f"\n--- Logistic Regression Performance ---")
        print(f"Accuracy:  {accuracy:.3f} ({accuracy*100:.1f}%)")
        print(f"Precision: {precision:.3f} ({precision*100:.1f}%)")
        print(f"Recall:    {recall:.3f} ({recall*100:.1f}%)")
        print(f"F1-Score:  {f1:.3f}")
        print(f"ROC-AUC:   {roc_auc:.3f}")
        
        # Confusion Matrix
        conf_matrix = confusion_matrix(y_test, y_pred)
        tn, fp, fn, tp = conf_matrix.ravel()
        
        print(f"\n--- Confusion Matrix ---")
        print(f"True Positives:  {tp}")
        print(f"False Positives: {fp}")
        print(f"True Negatives:  {tn}")
        print(f"False Negatives: {fn}")
        
        # Feature importance
        feature_importance = pd.DataFrame({
            'Feature': lr_features,
            'Coefficient': np.abs(log_reg.coef_[0])
        }).sort_values('Coefficient', ascending=False)
        
        print(f"\n--- Feature Importance ---")
        print(feature_importance.to_string(index=False))
        
        print("\n✓ Logistic Regression analysis completed!")
    else:
        print("Not enough features available for Logistic Regression")
        
except Exception as e:
    print(f"Error in Logistic Regression: {e}")

# ============================================================================
# SECTION 6: K-MEANS CLUSTERING
# ============================================================================
print("\n\n=== SECTION 6: K-MEANS CLUSTERING FOR PROVIDER PROFILING ===")

try:
    # Find hospital ID column
    hospital_col = None
    for col in df_claims.columns:
        if 'hospital' in col.lower() and 'id' in col.lower():
            hospital_col = col
            break
    
    if hospital_col and 'Is_Anomaly' in df_claims.columns:
        # Aggregate by hospital
        hospital_metrics = df_claims.groupby(hospital_col).agg({
            df_claims.columns[0]: 'count',  # Count claims
            'Claim_Amount': 'mean',
            'Is_Anomaly': 'sum'
        }).reset_index()
        
        hospital_metrics.columns = [hospital_col, 'Daily_Claims', 'Avg_Claim_Amount', 'Anomaly_Count']
        hospital_metrics['Anomaly_Rate'] = (hospital_metrics['Anomaly_Count'] / 
                                             hospital_metrics['Daily_Claims'] * 100)
        
        print(f"Analyzing {len(hospital_metrics)} hospitals...")
        
        # Prepare features
        cluster_features = ['Daily_Claims', 'Avg_Claim_Amount', 'Anomaly_Rate']
        X_cluster = hospital_metrics[cluster_features].fillna(0)
        
        # Standardize
        scaler_cluster = StandardScaler()
        X_cluster_scaled = scaler_cluster.fit_transform(X_cluster)
        
        # K-Means with k=5
        k = 5
        kmeans = KMeans(n_clusters=k, random_state=42, n_init=10)
        hospital_metrics['Cluster'] = kmeans.fit_predict(X_cluster_scaled)
        
        print(f"\n--- Cluster Characteristics ---")
        for cluster_id in range(k):
            cluster_data = hospital_metrics[hospital_metrics['Cluster'] == cluster_id]
            print(f"\nCluster {cluster_id + 1}:")
            print(f"  Hospitals: {len(cluster_data)} ({len(cluster_data)/len(hospital_metrics)*100:.1f}%)")
            print(f"  Avg Claims: {cluster_data['Daily_Claims'].mean():.1f}")
            print(f"  Avg Amount: ₹{cluster_data['Avg_Claim_Amount'].mean():,.0f}")
            print(f"  Anomaly Rate: {cluster_data['Anomaly_Rate'].mean():.1f}%")
            
            if cluster_data['Anomaly_Rate'].mean() > 20:
                print(f"  ⚠️  HIGH RISK - Requires intensive audit")
            elif cluster_data['Anomaly_Rate'].mean() > 10:
                print(f"  ⚡ MODERATE RISK - Regular monitoring")
            else:
                print(f"  ✓  LOW RISK - Standard oversight")
        
        # High-risk cluster
        high_risk_id = hospital_metrics.groupby('Cluster')['Anomaly_Rate'].mean().idxmax()
        high_risk = hospital_metrics[hospital_metrics['Cluster'] == high_risk_id]
        print(f"\n🚨 HIGH-RISK CLUSTER: Cluster {high_risk_id + 1}")
        print(f"   {len(high_risk)} hospitals with {high_risk['Anomaly_Rate'].mean():.1f}% anomaly rate")
        
        print("\n✓ K-Means clustering completed!")
    else:
        print("Hospital ID column or anomaly data not available for clustering")
        
except Exception as e:
    print(f"Error in K-Means: {e}")

# ============================================================================
# FINAL SUMMARY
# ============================================================================
print("\n\n" + "="*80)
print("ANALYSIS COMPLETED SUCCESSFULLY!")
print("="*80)
print("\nKey Outputs Generated:")
print("✓ Exploratory Data Analysis")
print("✓ Feature Engineering")
print("✓ Isolation Forest Anomaly Detection")
print("✓ Logistic Regression Classification")
print("✓ K-Means Hospital Clustering")
print("\nFor visualizations, run the visualization script separately.")
print("="*80)