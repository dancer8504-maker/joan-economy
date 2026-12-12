package com.joan.economy;

import android.app.Activity;
import android.os.Bundle;
import android.content.Intent;
import android.net.Uri;
import android.webkit.*;
import android.widget.*;
import android.view.*;
import android.graphics.Color;

public final class MainActivity extends Activity {
    private static final String HOME="https://dancer8504-maker.github.io/joan-economy/";
    private WebView web;
    private TextView status;
    private boolean failed;
    private boolean allowed(Uri u) {
        return "https".equalsIgnoreCase(u.getScheme())
            && "dancer8504-maker.github.io".equalsIgnoreCase(u.getHost())
            && u.getUserInfo()==null && (u.getPort()==-1||u.getPort()==443)
            && u.getPath()!=null && (u.getPath().equals("/joan-economy")||u.getPath().startsWith("/joan-economy/"));
    }
    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().setStatusBarColor(Color.rgb(16,36,60));
        getWindow().setNavigationBarColor(Color.rgb(16,36,60));
        LinearLayout root=new LinearLayout(this);root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(Color.WHITE);
        if(android.os.Build.VERSION.SDK_INT>=35){
            root.setOnApplyWindowInsetsListener((v,i)->{
                android.graphics.Insets x=i.getInsets(WindowInsets.Type.systemBars()|WindowInsets.Type.displayCutout());
                v.setPadding(x.left,x.top,x.right,x.bottom);return i;
            });
        }
        LinearLayout bar=new LinearLayout(this);
        status=new TextView(this); status.setText("JOAN ECONOMY");status.setTextColor(Color.rgb(16,36,60));
        status.setPadding(16,8,8,8);
        bar.addView(status,new LinearLayout.LayoutParams(0,-2,1));
        Button reload=new Button(this);reload.setText("새로고침");reload.setOnClickListener(v->load());
        bar.addView(reload);root.addView(bar);
        web=new WebView(this);root.addView(web,new LinearLayout.LayoutParams(-1,0,1));
        setContentView(root);
        WebSettings s=web.getSettings();
        s.setJavaScriptEnabled(true);s.setDomStorageEnabled(true);
        s.setAllowFileAccess(false);s.setAllowContentAccess(false);
        s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        s.setJavaScriptCanOpenWindowsAutomatically(false);s.setSupportMultipleWindows(false);
        s.setGeolocationEnabled(false);s.setMediaPlaybackRequiresUserGesture(true);
        s.setSafeBrowsingEnabled(true);
        CookieManager.getInstance().setAcceptThirdPartyCookies(web,false);
        WebView.setWebContentsDebuggingEnabled(false);
        web.setWebViewClient(new WebViewClient(){
            @Override public boolean shouldOverrideUrlLoading(WebView view,WebResourceRequest req){
                Uri u=req.getUrl();
                if(!req.isForMainFrame())return !allowed(u);
                if(allowed(u))return false;
                if(req.hasGesture()&&"https".equalsIgnoreCase(u.getScheme())&&u.getHost()!=null&&u.getUserInfo()==null){
                    try{startActivity(new Intent(Intent.ACTION_VIEW,u));}catch(Exception ex){status.setText("외부 브라우저를 열 수 없습니다.");}
                }
                return true;
            }
            @Override public void onPageStarted(WebView v,String url,android.graphics.Bitmap icon){
                if(!allowed(Uri.parse(url))){v.stopLoading();failed=true;status.setText("허용되지 않은 주소");return;}
                failed=false;status.setText("연결 중");
            }
            @Override public void onPageFinished(WebView v,String url){if(!failed&&allowed(Uri.parse(url)))status.setText("JOAN ECONOMY");}
            @Override public void onReceivedError(WebView v,WebResourceRequest req,WebResourceError err){if(req.isForMainFrame()){failed=true;status.setText("연결 실패 · 새로고침");}}
            @Override public void onReceivedHttpError(WebView v,WebResourceRequest req,WebResourceResponse res){if(req.isForMainFrame()){failed=true;status.setText("서버 오류 · 새로고침");}}
            @Override public void onReceivedSslError(WebView v,SslErrorHandler h,android.net.http.SslError err){h.cancel();failed=true;status.setText("보안 연결 실패");}
        });
        web.setWebChromeClient(new WebChromeClient(){
            @Override public void onPermissionRequest(PermissionRequest req){req.deny();}
        });
        load();
    }
    private void load(){failed=false;status.setText("연결 중");web.loadUrl(HOME);}
    @Override public void onBackPressed(){if(web.canGoBack())web.goBack();else super.onBackPressed();}
    @Override protected void onDestroy(){web.stopLoading();web.destroy();super.onDestroy();}
}
