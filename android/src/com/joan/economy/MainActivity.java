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
    private Button alerts;
    private int pendingMode=0;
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
        bar.addView(reload);
        alerts=new Button(this);alerts.setText("알림 설정");alerts.setOnClickListener(v->chooseAlerts());bar.addView(alerts);root.addView(bar);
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
        AlertJob.channel(this);
        load();
    }
    private void chooseAlerts(){
        int mode=AlertJob.mode(this);
        new android.app.AlertDialog.Builder(this).setTitle("경제뉴스 알림 설정")
            .setMessage("15분 간격 백그라운드 확인 요청 · 실제 실행은 절전 상태에 따라 지연됩니다. 확정 속보가 아닌 확인 후보입니다. 기존 알림은 중복 발송하지 않습니다.")
            .setNeutralButton("끄기",(d,w)->{AlertJob.disable(this);status.setText("알림 꺼짐");})
            .setNegativeButton("공식기관만",(d,w)->enableAlerts(1))
            .setPositiveButton("언론 후보 포함",(d,w)->enableAlerts(2)).show();
    }
    private void enableAlerts(int mode){
        if(android.os.Build.VERSION.SDK_INT>=33&&checkSelfPermission(android.Manifest.permission.POST_NOTIFICATIONS)!=android.content.pm.PackageManager.PERMISSION_GRANTED){
            pendingMode=mode;requestPermissions(new String[]{android.Manifest.permission.POST_NOTIFICATIONS},101);return;
        }
        status.setText(AlertJob.enable(this,mode)?"알림 확인 예약 완료":"알림 예약 실패 또는 권한 꺼짐");
    }
    @Override public void onRequestPermissionsResult(int code,String[] permissions,int[] results){
        super.onRequestPermissionsResult(code,permissions,results);
        if(code==101){int mode=pendingMode;pendingMode=0;if(mode>0&&results.length>0&&results[0]==android.content.pm.PackageManager.PERMISSION_GRANTED)enableAlerts(mode);else status.setText("알림 권한 미허용");}
    }
    private void load(){failed=false;status.setText("연결 중");web.loadUrl(HOME);}
    @Override public void onBackPressed(){if(web.canGoBack())web.goBack();else super.onBackPressed();}
    @Override protected void onDestroy(){web.stopLoading();web.destroy();super.onDestroy();}
}
