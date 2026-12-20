# Packaging the AWS demo

The production deployment uses a Python 3.12 x86-64 Lambda function behind an HTTP API in Sydney. The [SAM template](public.yaml) refers to a local build directory so a fresh deployment can use its own private package bucket.

## Assemble a package

Run these commands from the repository root with the Python dependencies installed and the virtual environment activated.

```sh
npm --prefix frontend ci
npm --prefix frontend run build
python -m pip install --target .aws-sam/v5 --platform manylinux2014_x86_64 --python-version 3.12 --only-binary=:all: --no-compile numpy==1.26.4
python infra/build.py
```

The converter reads the bundled V5 model, extracts its symmetric trees and checks the NumPy implementation against CatBoost on 64 inputs. It copies the app, read-only timetable, trained weights and prediction code into the same folder as the Linux dependency. Start with a fresh build directory for a new package.

## Deploy a separate copy

With an authenticated AWS profile and the AWS SAM CLI installed, confirm the selected Region in AWS Settings → View all projects → Overview → Additional Info → Region. Check spend status in AWS Settings → Billing. The commands below are for a project configured for Sydney. Deployment creates public endpoints and may consume credits.

```sh
sam validate --template-file infra/public.yaml --region ap-southeast-2
sam deploy --guided --template-file infra/public.yaml --region ap-southeast-2 --capabilities CAPABILITY_IAM
```

Choose a unique stack name and use the Link output for FOG_URL when testing your deployment. No secrets or project identifiers belong in the source tree. The public example uses request throttling. Remove an unused test stack and its deployment artifacts when finished.
