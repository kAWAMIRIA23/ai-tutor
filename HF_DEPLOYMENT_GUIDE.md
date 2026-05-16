# 🚀 Deploy to Hugging Face Spaces

This guide will help you deploy your AI Tutor Agent to **Hugging Face Spaces**.

## Prerequisites

1. **Hugging Face Account**: Create one at [huggingface.co](https://huggingface.co)
2. **Git**: [Download and install](https://git-scm.com/)
3. **Hugging Face CLI** (optional but recommended):
   ```bash
   pip install huggingface-hub
   ```

## Step 1: Generate Your Hugging Face Token

1. Go to [huggingface.co/settings/tokens](https://huggingface.co/settings/tokens)
2. Click **New token**
3. Choose **Write** access (needed to push changes)
4. Copy the token (keep it private!)

## Step 2: Login to Hugging Face

```bash
# Using huggingface-hub
python -m huggingface_hub.commands.cli login

# Or set environment variable
$env:HF_TOKEN="your_token_here"  # PowerShell
# export HF_TOKEN="your_token_here"  # Linux/Mac
```

## Step 3: Create a Space on Hugging Face

### Option A: Via Hugging Face Website (Easiest)

1. Go to [huggingface.co/new-space](https://huggingface.co/new-space)
2. Fill in details:
   - **Space name**: `ai-tutor-agent` (or your preferred name)
   - **License**: Choose one (e.g., MIT)
   - **Space SDK**: Select **Docker**
   - **Visibility**: Public or Private
3. Click **Create Space**

### Option B: Via Command Line

```bash
huggingface-cli repo create --type space --space-sdk docker ai-tutor-agent
```

## Step 4: Clone the Space Repository

After creating the space, you'll get a clone URL. Run:

```bash
git clone https://huggingface.co/spaces/YOUR_USERNAME/ai-tutor-agent
cd ai-tutor-agent
```

## Step 5: Copy Your Project to the Space

```bash
# Copy all files from your project
# Windows PowerShell example:
Copy-Item -Path "D:\New folder (2)\learn\*" -Destination "." -Recurse -Force

# Linux/Mac example:
# cp -r /path/to/learn/* .
```

**Key files to include:**
- ✅ `app.py` (entry point)
- ✅ `Dockerfile` (container config)
- ✅ `requirements.txt` (Python dependencies)
- ✅ `learning-agent/` directory (your app code)
- ✅ `config.yaml` (your configuration)
- ✅ `.env.example` (without actual secrets!)

**Files to EXCLUDE** (update `.gitignore`):
- ❌ `.env` (never commit credentials!)
- ❌ `/data/` (large files)
- ❌ `/db/` (local database)
- ❌ `/logs/`
- ❌ `node_modules/`, `__pycache__/`

## Step 6: Set Environment Variables on Hugging Face

Your app needs the `ANTHROPIC_API_KEY` to work. Set it on HF Spaces:

1. Go to your space: `huggingface.co/spaces/YOUR_USERNAME/ai-tutor-agent`
2. Click **Settings** (⚙️) → **Variables and secrets**
3. Click **Add variable**
4. **Name**: `ANTHROPIC_API_KEY`
5. **Value**: Your Anthropic API key (from [console.anthropic.com](https://console.anthropic.com/))
6. Choose **Secret** (not exposed in logs)
7. Click **Save**

⚠️ **Important**: Never commit your API key to git!

## Step 7: Push to Hugging Face

```bash
# Stage all changes
git add .

# Commit
git commit -m "Initial AI Tutor Agent deployment"

# Push to HF Spaces
git push origin main
```

Hugging Face will automatically build and deploy your Docker container. This may take 5-10 minutes.

## Step 8: Access Your Space

Once deployed, your app will be available at:
```
https://huggingface.co/spaces/YOUR_USERNAME/ai-tutor-agent
```

Hugging Face provides a public URL where anyone can access your app!

## Troubleshooting

### Build fails with "requirements not found"
- Make sure `requirements.txt` is in the root directory
- Check that all dependencies are spelled correctly

### Port issues
- HF Spaces uses port **7860** by default
- The `Dockerfile` and `app.py` already configure this

### API key not working
- Check that you set `ANTHROPIC_API_KEY` in **Settings → Variables and secrets**
- Make sure the key is valid (test it locally first)
- Restart the space: Go to **Settings** and click **Restart this Space**

### Large database/data files
- HF Spaces has storage limits (~15GB)
- Keep `/data/` small or use a cloud storage service (AWS S3, etc.)
- Consider initializing the vector DB on first run instead of committing it

### React frontend not showing
- If you need to serve the React frontend from the same server, uncomment the frontend build section in the Dockerfile
- Build and push: `npm run build` locally before deploying

## Optional: Using Gradio or Streamlit Instead

If you prefer a simpler UI, you can create a **Streamlit** or **Gradio** app instead:

**Streamlit example**:
```python
# app.py
import streamlit as st
from learning_agent.agent import TutorAgent

st.title("🎓 AI Tutor")
agent = TutorAgent()

question = st.text_input("Ask a question:")
if question:
    answer = agent.answer(question)
    st.write(answer)
```

Then HF Spaces automatically recognizes `app.py` with Streamlit!

## Next Steps

1. ✅ Create the Space
2. ✅ Set your API key
3. ✅ Push your code
4. ✅ Share the link!

---

**Need help?** Check the [HF Spaces documentation](https://huggingface.co/docs/hub/spaces-overview)
