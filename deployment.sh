docker buildx build --platform linux/amd64 -t imperialswemlsspring2025.azurecr.io/coursework6-gruningen:latest .
az acr login --name imperialswemlsspring2025
docker push imperialswemlsspring2025.azurecr.io/coursework6-gruningen:latest                           
# kubectl delete pod $(kubectl get pods -n gruningen -o jsonpath='{.items[?(@.metadata.labels.app=="aki-detection")].metadata.name}') -n gruningen
kubectl describe pod -n gruningen
