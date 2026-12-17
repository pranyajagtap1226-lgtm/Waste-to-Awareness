# Waste to Awareness ♻️

A working **VS Code starter project** based on the supplied hackathon concept.

## Included / not yet included
- ✅ Responsive web form: report location, problem, JPEG/PNG photo.
- ✅ Local prototype with report list, creation, status updates (stores `local_reports.json`).
- ✅ AWS Lambda HTTP API backend: stores photos in S3 and reports in DynamoDB.
- ✅ Optional Amazon Rekognition labels, optional Google Gemini image/text analysis.
- ✅ Simple reporting dashboard / status updates (admin token required in AWS mode).
- ⏳ **Not included:** WhatsApp/LemnAI, Make.com automation, live location extraction, Polly voice, notifications, RDS, EC2 deployment. These need additional integrations and accounts. This is a prototype, not a complete production service.

## Folder structure

```text
Waste-to-Awareness/
  index.html
  local_server.py
  lambda/
    lambda_function.py
  .gitignore
  .env.example
  requirements.txt
  README.md
```

## Step 1: Run immediately in VS Code (no AWS account needed)

1. Extract ZIP and select **File > Open Folder** in VS Code.
2. Open **Terminal > New Terminal**.
3. Make sure Python 3.9+ is installed.
4. Run:

```powershell
python local_server.py
```

5. Visit **http://localhost:8000**. Submit a test report and update its status.
6. Stop with `Ctrl+C`. Local reports are saved in `local_reports.json` (ignored by Git).

**Important:** Local mode does **not** run Rekognition/Gemini or store photos in S3. It only validates the photo and records that one was supplied. For real AI detection, deploy the AWS backend below.

## Step 2: AWS backend configuration

1. Create an S3 bucket (private; keep Block Public Access enabled) in your chosen AWS Region.
2. Create a DynamoDB table **WasteReports** with partition key `report_id` of type **String**. On-demand billing is convenient for prototypes.
3. Create a Python AWS Lambda function, e.g. `WasteAwarenessAPI`, using Python 3.12 or a currently supported runtime. Paste `lambda/lambda_function.py` into `lambda_function.py`. Set handler to `lambda_function.lambda_handler`. No third-party Gemini SDK required; `boto3` is used for AWS services.
4. Configure Lambda environment variables:
   - `REPORTS_TABLE=WasteReports`
   - `IMAGES_BUCKET=YOUR_BUCKET_NAME`
   - `ALLOWED_ORIGIN=http://localhost:8000` (change to real frontend origin when deployed)
   - `ADMIN_TOKEN=LONG_RANDOM_SECRET` (for status updates; do not hard-code into HTML)
   - `GEMINI_API_KEY=YOUR_SECRET_KEY` (optional; never put key in `index.html`)
   - `GEMINI_MODEL=gemini-2.5-flash` (optional; select one available in your account)
5. Lambda's execution role needs **CloudWatch Logs** plus minimal resource-scoped permissions: `dynamodb:PutItem`, `dynamodb:Scan`, `dynamodb:UpdateItem` on the report table; `s3:PutObject` on `YOUR_BUCKET/reports/*`; `rekognition:DetectLabels` (normally `Resource: *`). Access for S3-backed Rekognition calls depends on the setup, permissions and region. Never make your S3 bucket public.
6. Configure **API Gateway > HTTP API** with Lambda proxy integration, **payload format 2.0**, and these routes:
   - `GET /health`
   - `GET /reports`
   - `POST /reports`
   - `PATCH /reports/{report_id}`
   - `OPTIONS /{proxy+}` is optional if Gateway CORS is configured (recommended).
7. Configure API Gateway **CORS**: allowed origin `http://localhost:8000`, allowed methods `GET,POST,PATCH,OPTIONS`, allowed headers `content-type,x-admin-token`. Use a restrictive production origin.
8. Copy **Invoke URL** from API Gateway. In `index.html` change `const CLOUD_API_URL = '';` to the invoke URL. If routes include a stage segment, include the stage in that URL.
9. Run `python local_server.py` again to serve the page, then submit a photo. Verify S3, DynamoDB and CloudWatch logs.

**Security:** The admin token entered in the browser protects status changes only as a prototype. For a public deployment, replace this with proper login/role-based authorization (e.g. Amazon Cognito), API abuse controls/rate limits, privacy notices and retention policies. The `GET /reports` endpoint exposes report *text and locations* publicly to its callers. Do not report sensitive personal information. The simple `scan` shows up to 100 items, possibly fewer, and should be replaced with paginated queries for scale. The photo is small enough for API Gateway payload limits but base64 inflates its request size.

## Step 3: Git and GitHub

You don't manually create a `.git` file; `git init` creates a hidden **`.git/` folder** automatically.

```powershell
git init
git branch -M main
git add .
git commit -m "Initial Waste to Awareness prototype"
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPOSITORY.git
git push -u origin main
```

Create the empty GitHub repository first and use its real URL. Never commit API keys or photos containing personal data.

## Integration roadmap matching the hackathon poster

1. WhatsApp channel via LemnAI/authorized WhatsApp provider, inbound webhook to Make.com.
2. Make.com posts normalized form data to API Gateway (secure webhook authentication needed).
3. Lambda processes S3/Rekognition/Gemini; DynamoDB stores report and status.
4. Trigger verified maintenance-team notifications and status responses via WhatsApp.
5. Optional Polly voice responses; optional hosted admin dashboard on EC2.

## References
- AWS HTTP API/Lambda: https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-develop-integrations-lambda.html
- Amazon Rekognition: https://docs.aws.amazon.com/boto3/latest/reference/services/rekognition/client/detect_labels.html
- DynamoDB: https://docs.aws.amazon.com/boto3/latest/reference/services/dynamodb/table/put_item.html
- Gemini generateContent REST: https://aistudio.google.com/api-reference/generate-content/generate-content
