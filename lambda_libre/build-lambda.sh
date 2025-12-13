#!/bin/bash
# Clean up any previous build
rm -rf ./package ./lambda-deployment.zip

# Install only production dependencies (excludes dev dependencies)
uv pip install --target ./package .

# Copy Lambda function code
cp lambda_function.py libre_handler.py libre_client.py .env ./package/

# Create deployment package
cd package
zip -r ../lambda-deployment.zip .
cd ..

# Clean up package directory (optional, comment out if you want to inspect it)
rm -rf ./package