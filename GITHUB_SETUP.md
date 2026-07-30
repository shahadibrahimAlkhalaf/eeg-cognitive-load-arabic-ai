# GitHub setup

After verifying the project locally:

```bash
git init
git add .
git commit -m "Initial EEG cognitive-load classification pipeline"
git branch -M main
git remote add origin YOUR_REPOSITORY_URL
git push -u origin main
```

Do not upload the downloaded EDF data files unless the dataset license and
repository policy clearly permit redistribution. The `.gitignore` excludes them.
