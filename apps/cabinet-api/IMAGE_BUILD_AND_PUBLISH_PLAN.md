# Image Build and Publish Plan

This document outlines the planned process for building and publishing the `cabinet-api` image for future stages.

## Stage 30 Objective
In Stage 30, we will build the Containerfile defined in this directory and publish it to the local registry or a designated artifact repository.

## Planned Steps
1. **Build Image**: 
   `docker build -t localhost/ai-platform-cabinet-api:0.1.0 -f Containerfile .`
2. **Tag Image**:
   Tag the image appropriately for the production environment registry.
3. **Publish Image**:
   Push the image to the designated registry.
4. **Update GitOps**:
   Modify `gitops/staged-apps/cabinet-api-real/deployment.yaml` to use the new image.
5. **Verify**:
   Roll forward the deployment and verify the endpoints defined in `API_CONTRACT.md` and `HEALTH_CONTRACT.md` are accessible.

*Note: No images are built or published during Stage 29.*
