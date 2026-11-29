<?php
require_once '/wordpress/wp-load.php';
$c = json_decode(file_get_contents('/wordpress/content.json'), true);
$mode = trim(file_get_contents('/wordpress/mode.txt'));
function blocks($d) {
  $rows = ''; foreach ($d['items'] as $i) $rows .= "<tr><td>".esc_html($i[0])."</td><td>".esc_html($i[1])."</td></tr>";
  $hours = ''; foreach ($d['hours'] as $h) $hours .= "<!-- wp:list-item --><li>".esc_html($h[0]).": ".esc_html($h[1])."</li><!-- /wp:list-item -->";
  return "<!-- wp:paragraph --><p>".esc_html($d['intro'])."</p><!-- /wp:paragraph -->"
   ."<!-- wp:heading --><h2 class=\"wp-block-heading\">".esc_html($d['price_label'])."</h2><!-- /wp:heading -->"
   ."<!-- wp:table --><figure class=\"wp-block-table\"><table><thead><tr><th>".esc_html($d['item_label'])."</th><th>".esc_html($d['cost_label'])."</th></tr></thead><tbody>$rows</tbody></table></figure><!-- /wp:table -->"
   ."<!-- wp:heading --><h2 class=\"wp-block-heading\">".esc_html($d['hours_label'])."</h2><!-- /wp:heading -->"
   ."<!-- wp:list --><ul class=\"wp-block-list\">$hours</ul><!-- /wp:list -->"
   ."<!-- wp:paragraph --><p>".esc_html($d['phone_label']).": <a href=\"tel:".preg_replace('/\s/','',$d['phone'])."\">".esc_html($d['phone'])."</a></p><!-- /wp:paragraph -->";
}
function el_widget($type, $settings) { return ['id'=>substr(md5(uniqid('',true)),0,7),'elType'=>'widget','widgetType'=>$type,'settings'=>$settings,'elements'=>[]]; }
function elementor($d) {
  $w = [el_widget('text-editor',['editor'=>'<p>'.esc_html($d['intro']).'</p>']), el_widget('heading',['title'=>$d['price_label'],'header_size'=>'h2'])];
  foreach ($d['items'] as $i) $w[] = el_widget('text-editor',['editor'=>'<p><strong>'.esc_html($i[0]).'</strong> '.esc_html($i[1]).'</p>']);
  $w[] = el_widget('heading',['title'=>$d['hours_label'],'header_size'=>'h2']);
  $items=[]; foreach ($d['hours'] as $h) $items[] = ['_id'=>substr(md5($h[0]),0,7),'text'=>$h[0].': '.$h[1]];
  $w[] = el_widget('icon-list',['icon_list'=>$items]);
  $w[] = el_widget('button',['text'=>$d['phone_label'].': '.$d['phone'],'link'=>['url'=>'tel:'.preg_replace('/\s/','',$d['phone'])]]);
  $col = ['id'=>substr(md5(uniqid('',true)),0,7),'elType'=>'column','settings'=>['_column_size'=>100],'elements'=>$w];
  $sec = ['id'=>substr(md5(uniqid('',true)),0,7),'elType'=>'section','settings'=>[],'elements'=>[$col]];
  return [$sec];
}
foreach (['en','sw'] as $lang) {
  $d = $c[$lang];
  if ($mode === 'woo') {
    $p = new WC_Product_Simple(); $p->set_name($d['title'].' '.$d['items'][1][0]); $p->set_slug("product-$lang");
    $p->set_regular_price('2500'); $p->set_description($d['intro'].' '.$d['phone_label'].': '.$d['phone']); $p->set_status('publish'); $p->save();
    continue;
  }
  $id = wp_insert_post(['post_type'=>'page','post_status'=>'publish','post_title'=>$d['title'],'post_name'=>"page-$lang",
        'post_content'=> $mode==='blocks' ? blocks($d) : '']);
  if (str_starts_with($mode, 'elementor')) {
    update_post_meta($id, '_elementor_edit_mode', 'builder');
    update_post_meta($id, '_elementor_template_type', 'wp-page');
    update_post_meta($id, '_elementor_version', ELEMENTOR_VERSION);
    update_post_meta($id, '_elementor_data', wp_slash(wp_json_encode(elementor($d))));
  }
}
update_option('permalink_structure', '/%postname%/'); flush_rewrite_rules();
echo "done $mode\n";
