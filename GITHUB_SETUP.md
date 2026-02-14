# 🚀 GitHub Setup Guide

## Step-by-Step Instructions

### 1. Create GitHub Repository

1. Go to https://github.com/new
2. Fill in repository details:
   - **Repository name**: `vision-avatar`
   - **Description**: `AI Avatar Synthesis Platform - Transform videos into AI-powered avatars with voice cloning`
   - **Visibility**: Choose Public or Private
   - **DO NOT** initialize with README, .gitignore, or license (we already have these)
3. Click "Create repository"

### 2. Initialize Local Git Repository

Open terminal in your project directory and run:

```bash
cd /Users/tariqalagha/Desktop/Avatar/Duix-Avatar

# Initialize git
git init

# Configure git (use your GitHub email and name)
git config user.name "Your Name"
git config user.email "your.email@example.com"

# Add all files
git add .

# Create initial commit
git commit -m "Initial commit: Vision Avatar - AI Avatar Synthesis Platform

- Complete SaaS migration from Electron
- Production-ready video-to-avatar synthesis pipeline
- GPU service integration (F2F + TTS)
- Celery background workers
- PostgreSQL + Redis infrastructure
- Docker deployment configuration
- Comprehensive documentation
- Security controls and monitoring
- Rebranded from Duix to Vision Avatar"
```

### 3. Connect to GitHub

Replace `yourusername` with your actual GitHub username:

```bash
# Add remote repository
git remote add origin https://github.com/yourusername/vision-avatar.git

# Rename branch to main (if needed)
git branch -M main

# Push to GitHub
git push -u origin main
```

### 4. Verify Upload

1. Go to https://github.com/yourusername/vision-avatar
2. You should see all your files
3. README.md will be displayed on the repository homepage

### 5. Configure Repository Settings (Optional)

#### Add Topics
Go to repository → About (gear icon) → Add topics:
- `ai`
- `avatar`
- `video-synthesis`
- `voice-cloning`
- `fastapi`
- `vue`
- `docker`
- `celery`
- `saas`
- `python`

#### Enable GitHub Pages (Optional)
Settings → Pages → Deploy from branch → Select `main` branch

#### Add Repository Description
Settings → General → Description:
```
AI Avatar Synthesis Platform - Transform videos into AI-powered avatars with voice cloning and video synthesis
```

#### Set Website URL
Settings → General → Website:
```
https://yourusername.github.io/vision-avatar
```

### 6. Create GitHub Actions (Optional)

Create `.github/workflows/ci.yml` for automated testing:

```yaml
name: CI

on:
  push:
    branches: [ main ]
  pull_request:
    branches: [ main ]

jobs:
  test:
    runs-on: ubuntu-latest
    
    steps:
    - uses: actions/checkout@v3
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.11'
    
    - name: Install dependencies
      run: |
        cd backend
        pip install -r requirements.txt
    
    - name: Run tests
      run: |
        cd backend
        pytest
```

### 7. Protect Main Branch (Recommended)

Settings → Branches → Add rule:
- Branch name pattern: `main`
- ✅ Require pull request reviews before merging
- ✅ Require status checks to pass before merging
- ✅ Require branches to be up to date before merging

### 8. Add Collaborators (If Team Project)

Settings → Collaborators → Add people

## Troubleshooting

### Issue: Permission Denied

If you get "Permission denied (publickey)" error:

```bash
# Generate SSH key
ssh-keygen -t ed25519 -C "your.email@example.com"

# Add to SSH agent
eval "$(ssh-agent -s)"
ssh-add ~/.ssh/id_ed25519

# Copy public key
cat ~/.ssh/id_ed25519.pub

# Add to GitHub: Settings → SSH and GPG keys → New SSH key
```

Then use SSH URL instead:
```bash
git remote set-url origin git@github.com:yourusername/vision-avatar.git
git push -u origin main
```

### Issue: Large Files

If you have files larger than 100MB:

```bash
# Install Git LFS
brew install git-lfs  # macOS
# or
apt-get install git-lfs  # Linux

# Initialize Git LFS
git lfs install

# Track large files
git lfs track "*.mp4"
git lfs track "*.wav"

# Add .gitattributes
git add .gitattributes
git commit -m "Add Git LFS tracking"
git push
```

### Issue: Already Exists

If repository already exists:

```bash
# Remove existing remote
git remote remove origin

# Add correct remote
git remote add origin https://github.com/yourusername/vision-avatar.git

# Force push (WARNING: This overwrites remote)
git push -u origin main --force
```

## Next Steps After GitHub Setup

1. **Update README.md** with your actual GitHub username
2. **Add GitHub repository URL** to documentation
3. **Create releases** for version tags
4. **Set up CI/CD** with GitHub Actions
5. **Enable Dependabot** for security updates
6. **Add issue templates** for bug reports and features
7. **Create CONTRIBUTING.md** for contribution guidelines

## Verification Checklist

- [ ] Repository created on GitHub
- [ ] Local git initialized
- [ ] All files committed
- [ ] Remote added
- [ ] Code pushed to GitHub
- [ ] README displays correctly
- [ ] Topics added
- [ ] Description set
- [ ] License visible
- [ ] .gitignore working (no .env files pushed)

## Success!

Your Vision Avatar project is now on GitHub! 🎉

**Repository URL**: https://github.com/yourusername/vision-avatar

Share it with:
```
git clone https://github.com/yourusername/vision-avatar.git
```
