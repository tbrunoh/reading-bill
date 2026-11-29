#!/bin/bash
# usage: run_mode.sh MODE  (blocks | elementor | woo)
MODE=$1; PORT=9400
case $MODE in
  blocks) STEPS='' ;;
  elementor) STEPS='{"step":"installTheme","themeData":{"resource":"wordpress.org/themes","slug":"hello-elementor"},"options":{"activate":true}},{"step":"installPlugin","pluginData":{"resource":"wordpress.org/plugins","slug":"elementor"}},' ;;
  elementor_tt5) STEPS='{"step":"installPlugin","pluginData":{"resource":"wordpress.org/plugins","slug":"elementor"}},' ;;
  woo) STEPS='{"step":"installPlugin","pluginData":{"resource":"wordpress.org/plugins","slug":"woocommerce"}},' ;;
esac
cat > bp_$MODE.json <<BP
{"landingPage":"/","preferredVersions":{"php":"8.3","wp":"latest"},"steps":[
 $STEPS
 {"step":"writeFile","path":"/wordpress/content.json","data":$(python3 -c 'import json;print(json.dumps(open("content.json").read()))')},
 {"step":"writeFile","path":"/wordpress/mode.txt","data":"$MODE"},
 {"step":"writeFile","path":"/wordpress/make_pages.php","data":$(python3 -c 'import json;print(json.dumps(open("make_pages.php").read()))')},
 {"step":"runPHP","code":"<?php include '/wordpress/make_pages.php';"}
]}
BP
npx wp-playground-cli server --port=$PORT --blueprint=bp_$MODE.json > server_$MODE.log 2>&1 &
PID=$!
for i in $(seq 1 120); do sleep 3; curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:$PORT/ 2>/dev/null | grep -q 200 && break; done
mkdir -p out
if [ $MODE = woo ]; then PATHS="product/product-en product/product-sw"; else PATHS="page-en page-sw"; fi
for p in $PATHS; do curl -sL "http://127.0.0.1:$PORT/$p/" -o "out/${MODE}_$(basename $p).html"; echo "$MODE $p $(wc -c < out/${MODE}_$(basename $p).html)"; done
pkill -f wp-playground; sleep 3
