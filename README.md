# Smart Weekend Travel Agent
![AWS](https://img.shields.io/badge/AWS-EC2%20%7C%20S3%20%7C%20IAM-232F3E?style=for-the-badge&logo=amazon-aws&logoColor=white)
![Terraform](https://img.shields.io/badge/Terraform-Infrastructure%20as%20Code-7B42BC?style=for-the-badge&logo=terraform&logoColor=white)
![Python](https://img.shields.io/badge/Python-Flask-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Gemini AI](https://img.shields.io/badge/Google-Gemini%20API-4285F4?style=for-the-badge&logo=google&logoColor=white)

## 1. Project Overview & Purpose
The **Smart Weekend Travel Agent** is a cloud-hosted, AI-powered web application designed to generate tailored weekend travel itineraries and minimalist carry-on packing lists based on user preferences. The primary objective of the project is to simplify trip planning and prevent overpacking by combining Generative AI with structured travel parameters such as destination, duration, season, luggage constraints, budget, travel companions, children, and personal interests.

* **Source Code Repository:** https://github.com/Sedat52524/smart-travel-agent

## 2. System Architecture & Tech Stack
The application backend is built using **Python 3** and the **Flask** web framework, which handles HTTP routing, input validation, API orchestration, and dynamic HTML template rendering. Core intelligence is powered by the **Google Gemini API** via the `google-genai` SDK, processing structured prompt engineering to generate formatted Markdown travel guides complete with daily schedules, local dining recommendations, and capsule packing checklists.

On the frontend, the user interface is developed with **HTML5**, custom **CSS3** utilizing CSS variables, and vanilla **JavaScript**. To ensure accessibility and a modern user experience, the application provides instant UI and AI-output localization across six languages—English, Swedish, Turkish, Spanish, German, and Arabic with full right-to-left (RTL) layout support—alongside an interactive Dark and Light mode toggle persisted via browser `localStorage`. Furthermore, the application is configured as a **Progressive Web App (PWA)** using a `manifest.json` file and a Service Worker (`sw.js`), enabling users to install the web application natively onto both desktop operating systems and mobile devices.

The production environment is architected for the **AWS Europe (Stockholm)** region (`eu-north-1`). An **AWS EC2** `t3.micro` instance running Amazon Linux 2023 serves the application using **Gunicorn** as the production WSGI server on local port 8000, positioned behind an **Nginx** reverse proxy listening on public port 80. Generated itineraries are automatically saved as downloadable Markdown (`.md`) files in an **Amazon S3** bucket (`smart-travel-plans-sedat-2026`) using the `boto3` SDK. Rather than hardcoding sensitive AWS access keys, the EC2 instance authenticates securely through an attached **AWS IAM** Instance Profile (`EC2-TravelAgent-S3-Role`) granted `AmazonS3FullAccess`.

## 3. Cloud Deployment & Security Workflow
Development followed a structured version-control workflow in Visual Studio Code, with code changes pushed to GitHub and pulled onto the production server via Git. To protect sensitive credentials, the `GEMINI_API_KEY` and `S3_BUCKET_NAME` variables are isolated in an untracked `.env` file on the server and loaded at runtime via `python-dotenv`. Network security is enforced through an AWS Security Group that restricts inbound traffic strictly to SSH on port 22 for server administration and HTTP on port 80 for public web traffic, while Gunicorn remains bound exclusively to `127.0.0.1:8000`. In addition, the Amazon S3 bucket is configured with all public access blocked, ensuring that stored travel plans are accessed and served strictly through the application backend.

## 4. Challenges & Solutions
* **Consistent AI Formatting Across Languages:** Maintaining structured formatting across six different languages without breaking the frontend layout was resolved by engineering a strict system prompt that injects the selected target language parameter alongside explicit Markdown formatting rules.
* **Secure Cloud Storage Without Hardcoded Keys:** Avoiding exposed AWS credentials in the public GitHub repository was solved by attaching an IAM Role directly to the EC2 instance so `boto3` could authenticate seamlessly via AWS Instance Metadata.
* **Production Serving on Linux:** Because Flask's built-in development server is not suitable for public production traffic, the deployment was hardened by configuring Gunicorn behind an Nginx reverse proxy on port 80, delivering reliable performance and full PWA compatibility.
