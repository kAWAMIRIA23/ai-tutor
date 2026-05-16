# 🎯 Quick Reference - Deploy to Hugging Face Spaces

## In 5 Steps

### 1. **Create a Space**
   - Go to [huggingface.co/new-space](https://huggingface.co/new-space)
   - SDK: **Docker**
   - Name: `ai-tutor-agent`

### 2. **Clone & Add Your Code**
   ```powershell
   git clone https://huggingface.co/spaces/YOUR_USERNAME/ai-tutor-agent
   cd ai-tutor-agent
   Copy-Item -Path "D:\New folder (2)\learn\*" -Destination "." -Recurse
   ```

### 3. **Set API Key in HF Spaces**
   - Go to Space **Settings** → **Variables and secrets**
   - Add: `ANTHROPIC_API_KEY` = your key
   - Click **Save**

### 4. **Push to Hugging Face**
   ```powershell
   git add .
   git commit -m "Initial deployment"
   git push -u origin main
   ```

### 5. **Done! 🎉**
   - Your space: `https://huggingface.co/spaces/YOUR_USERNAME/ai-tutor-agent`
   - Wait 5-10 minutes for build to complete

---

## Or Use the Deploy Script (Easier!)

**PowerShell (Windows)**:
```powershell
powershell -ExecutionPolicy Bypass -File deploy_to_hf.ps1
```

**Bash (Linux/Mac)**:
```bash
bash deploy_to_hf.sh
```

---

## Files Already Created for HF Deployment

✅ **app.py** - Entry point for Hugging Face
✅ **Dockerfile** - Container configuration  
✅ **requirements.txt** - Python dependencies
✅ **HF_DEPLOYMENT_GUIDE.md** - Detailed guide
✅ **deploy_to_hf.ps1** - PowerShell deployment script
✅ **deploy_to_hf.sh** - Bash deployment script

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| Build fails | Check `requirements.txt` exists in root |
| API key not working | Set in **Settings → Variables and secrets** |
| Port error | Port 7860 is already configured |
| Data too large | HF Spaces has ~15GB limit |

---

## Next: Build Your Space

```powershell
# Windows - run from project root (d:\New folder (2)\learn)
powershell -ExecutionPolicy Bypass -File deploy_to_hf.ps1
```

Then:
1. Enter your HF username
2. Enter your space name
3. Watch the magic happen! ✨
