"""Root-level SageMaker training entry point required by script-mode estimators."""
from scripts.sagemaker_train import main

if __name__ == "__main__":
    main()
