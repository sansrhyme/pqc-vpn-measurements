#!/usr/bin/env bash
# Run on A. Finds the highest MTU that passes A<->B (writes /etc/vpnlab-mtu), then starts the full series in tmux.
# The published data set used: CPULAR="4 2 1", MTUs 400 800 1500, 20 parallel streams (about 13 h).
sudo mtubul
tmux new-session -d -s seri 'seritest; echo; echo "done - press Enter"; read'
echo "series started: tmux attach -t seri   (detach: Ctrl+b d)"
