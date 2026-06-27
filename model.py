import pandas as pd
import numpy as np
import joblib
import warnings
warnings.filterwarnings('ignore')

from sklearn import preprocessing
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split, GridSearchCV, StratifiedKFold
from sklearn.utils import resample
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score, precision_score, recall_score, f1_score

def train_and_save_model():
    print("="*60)
    print("START")
    print("="*60)


    print(" Loading dataset...")
    df = pd.read_csv('survey lung cancer.csv')
    print(f" Data loaded: {df.shape[0]} rows, {df.shape[1]} columns")


    print("\n Data cleaning...")
    df_clean = df.drop_duplicates()
    duplicates_removed = df.shape[0] - df_clean.shape[0]
    print(f" Duplicates removed: {duplicates_removed} rows")
    print(f"   Rows remaining: {df_clean.shape[0]}")


    print("\n Preprocessing data...")
    
    # Label Encoding
    le = preprocessing.LabelEncoder()
    categorical_columns = [
        'GENDER', 'LUNG_CANCER', 'SMOKING', 'YELLOW_FINGERS',
        'ANXIETY', 'PEER_PRESSURE', 'CHRONIC DISEASE', 'FATIGUE ',
        'ALLERGY ', 'WHEEZING', 'ALCOHOL CONSUMING', 'COUGHING',
        'SHORTNESS OF BREATH', 'SWALLOWING DIFFICULTY', 'CHEST PAIN'
    ]
    
    for col in categorical_columns:
        df_clean[col] = le.fit_transform(df_clean[col])
    
    print(f" Label encoding completed")
    
    # Feature Selection
    df_selected = df_clean.drop(columns=['GENDER', 'AGE', 'SMOKING', 'SHORTNESS OF BREATH'])
    
    # Feature Engineering
    df_selected['ANXIETY_YELLOW_INTERACTION'] = df_selected['ANXIETY'] * df_selected['YELLOW_FINGERS']
    print(f" Feature engineering completed")


    print("\n Handling class imbalance...")
    
    # Check initial distribution
    class_dist = df_selected['LUNG_CANCER'].value_counts()
    print(f"   Before balancing: Class 0={class_dist[0]}, Class 1={class_dist[1]}")
    
    # Separate classes
    df_majority = df_selected[df_selected.LUNG_CANCER == 0]
    df_minority = df_selected[df_selected.LUNG_CANCER == 1]
    
    # Upsample minority class
    df_minority_upsampled = resample(
        df_minority,
        replace=True,
        n_samples=len(df_majority),
        random_state=42
    )
    
    # Combine
    df_balanced = pd.concat([df_majority, df_minority_upsampled])
    df_balanced = df_balanced.sample(frac=1, random_state=42).reset_index(drop=True)
    
    balanced_dist = df_balanced['LUNG_CANCER'].value_counts()
    print(f"   After balancing: Class 0={balanced_dist[0]}, Class 1={balanced_dist[1]}")
    print(f" Data balanced: {len(df_balanced)} total rows")


    print("\n Splitting data...")
    
    # Prepare features and target
    X = df_balanced.drop('LUNG_CANCER', axis=1)
    y = df_balanced['LUNG_CANCER']
    
    # Split data: 80% training, 20% testing
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, 
        test_size=0.2, 
        random_state=42, 
        stratify=y
    )
    
    print(f" Data split completed:")
    print(f"   Training set: {X_train.shape[0]} samples")
    print(f"   Testing set:  {X_test.shape[0]} samples")
    print(f"   Total features: {X_train.shape[1]}")


    print("\n HYPERPARAMETER TUNING...")
    
    # Parameter grid yang lebih sederhana untuk mengurangi warning
    param_grid = {
        'n_estimators': [100, 200],
        'max_depth': [10, 15, None],
        'min_samples_split': [2, 5]
    }
    
    print(f" Parameter grid untuk tuning:")
    for param, values in param_grid.items():
        print(f"   {param}: {values}")
    
    # Create base model
    rf_base = RandomForestClassifier(random_state=42, n_jobs=1)  # n_jobs=1 untuk hindari warning
    
    # Setup GridSearchCV dengan 3-fold cross validation (lebih cepat)
    print(f"\n Running GridSearchCV with 3-fold cross validation...")
    
    # Nonaktifkan verbose untuk output yang lebih bersih
    grid_search = GridSearchCV(
        estimator=rf_base,
        param_grid=param_grid,
        cv=StratifiedKFold(n_splits=3, shuffle=True, random_state=42),
        scoring='accuracy',
        n_jobs=1,  # Set ke 1 untuk hindari parallel warning
        verbose=0   # Nonaktifkan verbose output
    )
    
    # Train dengan grid search
    print("    Training in progress... (may take a moment)")
    grid_search.fit(X_train, y_train)
    
    print(f"\n Hyperparameter tuning completed!")
    print(f" Best Parameters: {grid_search.best_params_}")
    print(f" Best CV Score: {grid_search.best_score_:.4f}")


    print("\n Training final model with best parameters...")
    
    # Gunakan model terbaik dari grid search
    best_rf = grid_search.best_estimator_
    
    # Train final model
    best_rf.fit(X_train, y_train)
    print(" Final model training completed")


    print("\n Evaluating model performance...")
    
    # Predictions
    y_train_pred = best_rf.predict(X_train)
    y_test_pred = best_rf.predict(X_test)
    
    # Calculate metrics
    train_accuracy = accuracy_score(y_train, y_train_pred)
    test_accuracy = accuracy_score(y_test, y_test_pred)
    test_precision = precision_score(y_test, y_test_pred)
    test_recall = recall_score(y_test, y_test_pred)
    test_f1 = f1_score(y_test, y_test_pred)
    
    print(f" Model Performance:")
    print(f"   Training Accuracy: {train_accuracy:.4f} ({train_accuracy*100:.2f}%)")
    print(f"   Testing Accuracy:  {test_accuracy:.4f} ({test_accuracy*100:.2f}%)")
    print(f"   Testing Precision: {test_precision:.4f}")
    print(f"   Testing Recall:    {test_recall:.4f}")
    print(f"   Testing F1-Score:  {test_f1:.4f}")
    
    # Classification report
    print(f"\n Classification Report (Testing Set):")
    print(classification_report(y_test, y_test_pred, target_names=['No Cancer', 'Cancer']))
    
    # Confusion matrix
    cm = confusion_matrix(y_test, y_test_pred)
    print(f" Confusion Matrix (Testing Set):")
    print(f"   True Negatives:  {cm[0,0]}")
    print(f"   False Positives: {cm[0,1]}")
    print(f"   False Negatives: {cm[1,0]}")
    print(f"   True Positives:  {cm[1,1]}")


    print("\n Feature Importance Analysis:")
    
    feature_importance = pd.DataFrame({
        'feature': X.columns,
        'importance': best_rf.feature_importances_
    }).sort_values('importance', ascending=False)
    
    print(f"Top 10 Most Important Features:")
    for idx, row in feature_importance.head(10).iterrows():
        print(f"   {row['feature']:30}: {row['importance']:.4f}")


    print("\n Saving model and artifacts...")
    
    # Save model
    joblib.dump(best_rf, 'model.pkl')
    print(f" Model saved as: model.pkl")
    
    # Save feature names
    joblib.dump(X.columns.tolist(), 'feature_names.pkl')
    print(f" Feature names saved as: feature_names.pkl")
    
    # Save feature importance
    joblib.dump(feature_importance, 'feature_importance.pkl')
    print(f" Feature importance saved as: feature_importance.pkl")
    
    # Save metadata dengan hyperparameter info
    import json
    metadata = {
        'model_info': {
            'type': 'RandomForest',
            'best_params': grid_search.best_params_,
            'best_cv_score': float(grid_search.best_score_),
            'random_state': 42
        },
        'performance': {
            'train_accuracy': float(train_accuracy),
            'test_accuracy': float(test_accuracy),
            'test_precision': float(test_precision),
            'test_recall': float(test_recall),
            'test_f1': float(test_f1)
        },
        'dataset_info': {
            'n_samples': len(df_balanced),
            'n_features': X.shape[1],
            'class_distribution': {
                'no_cancer': int(balanced_dist[0]),
                'cancer': int(balanced_dist[1])
            }
        },
        'hyperparameter_tuning': {
            'method': 'GridSearchCV',
            'cv_folds': 3,
            'scoring': 'accuracy',
            'n_parameters_tested': len(grid_search.cv_results_['params'])
        },
        'training_date': pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')
    }
    
    with open('model_metadata.json', 'w') as f:
        json.dump(metadata, f, indent=2)
    print(f" Model metadata saved as: model_metadata.json")


    print("\n" + "="*60)
    print("TRAINING WITH HYPERPARAMETER TUNING COMPLETED!")
    print("="*60)
    
    print(f"\n Files created:")
    print(f"   1. model.pkl               - Trained model (best parameters)")
    print(f"   2. feature_names.pkl       - Feature names")
    print(f"   3. feature_importance.pkl  - Feature importance")
    print(f"   4. model_metadata.json     - Complete model info")
    
    print(f"\n Best Model Performance (Testing Set):")
    print(f"   • Accuracy:  {test_accuracy:.4f} ({test_accuracy*100:.2f}%)")
    print(f"   • Precision: {test_precision:.4f}")
    print(f"   • Recall:    {test_recall:.4f}")
    print(f"   • F1-Score:  {test_f1:.4f}")
    
    print(f"\n Best Hyperparameters:")
    for param, value in grid_search.best_params_.items():
        print(f"   • {param}: {value}")
    
    print(f"\n Model is ready for deployment!")
    
    return best_rf, X_test, y_test, feature_importance, grid_search

if __name__ == "__main__":
    import os
    os.environ['PYTHONWARNINGS'] = 'ignore'
    
    train_and_save_model()