# check port in used
sudo ss -ltnp '( sport = :8081 or sport = :9000 )'

# kill vscode
pkill -x code

# remove cache service worker
rm -rf ~/.config/Code/Service\ Worker
rm -rf ~/.config/Code/Cache
rm -rf ~/.config/Code/CachedData
rm -rf ~/.config/Code/GPUCache
rm -rf ~/.config/Code/Code\ Cache