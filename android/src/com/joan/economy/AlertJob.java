package com.joan.economy;

import android.app.*;
import android.app.job.*;
import android.content.*;
import android.content.pm.PackageManager;
import android.os.Build;
import android.util.Log;
import java.net.URL;
import javax.net.ssl.HttpsURLConnection;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.time.OffsetDateTime;
import java.util.*;
import org.json.*;

public final class AlertJob extends JobService {
    static final int JOB=1201;
    static final String CHANNEL="joan_breaking_candidates";
    static final String PREF="joan_alerts_v1";
    static final String ENDPOINT="https://dancer8504-maker.github.io/joan-economy/data/breaking.json";
    private volatile boolean stopped;
    static int mode(Context c){return c.getSharedPreferences(PREF,MODE_PRIVATE).getInt("mode",0);}
    static void channel(Context c){
        NotificationChannel ch=new NotificationChannel(CHANNEL,"경제뉴스 확인 후보",NotificationManager.IMPORTANCE_DEFAULT);
        ch.setDescription("제목 기반 경제뉴스 후보 · 실제 중요도와 사실관계는 확인 필요");
        c.getSystemService(NotificationManager.class).createNotificationChannel(ch);
    }
    static boolean permitted(Context c){
        return (Build.VERSION.SDK_INT<33||c.checkSelfPermission(android.Manifest.permission.POST_NOTIFICATIONS)==PackageManager.PERMISSION_GRANTED)
            &&c.getSystemService(NotificationManager.class).areNotificationsEnabled();
    }
    static boolean enable(Context c,int mode){
        if(!permitted(c)||(mode!=1&&mode!=2))return false;
        SharedPreferences p=c.getSharedPreferences(PREF,MODE_PRIVATE);
        p.edit().putInt("mode",mode).putLong("enabledAt",System.currentTimeMillis()).apply();
        JobInfo info=new JobInfo.Builder(JOB,new ComponentName(c,AlertJob.class))
            .setRequiredNetworkType(JobInfo.NETWORK_TYPE_ANY)
            .setPeriodic(15*60*1000L).setPersisted(true).build();
        try{
            if(c.getSystemService(JobScheduler.class).schedule(info)==JobScheduler.RESULT_SUCCESS)return true;
        }catch(RuntimeException e){Log.w("JOAN","Alert scheduling failed",e);}
        disable(c);return false;
    }
    static void disable(Context c){
        c.getSharedPreferences(PREF,MODE_PRIVATE).edit().putInt("mode",0).apply();
        c.getSystemService(JobScheduler.class).cancel(JOB);
        c.getSystemService(NotificationManager.class).cancel(JOB);
    }
    @Override public boolean onStartJob(JobParameters params){
        stopped=false;
        if(mode(this)==0||!permitted(this))return false;
        new Thread(()->{boolean retry=false;try{check();}catch(Exception e){retry=true;Log.w("JOAN","Alert feed unavailable: "+e.getClass().getSimpleName());}
            if(!stopped)jobFinished(params,retry);},"joan-alert-check").start();
        return true;
    }
    @Override public boolean onStopJob(JobParameters params){stopped=true;return mode(this)!=0;}
    static long parse(String value){return OffsetDateTime.parse(value).toInstant().toEpochMilli();}
    private static JSONObject fetch() throws Exception {
        HttpsURLConnection c=(HttpsURLConnection)new URL(ENDPOINT).openConnection();
        c.setInstanceFollowRedirects(false);c.setConnectTimeout(12000);c.setReadTimeout(12000);
        c.setUseCaches(false);c.setRequestProperty("Cache-Control","no-cache");
        try{
            if(c.getResponseCode()!=200)throw new IOException("HTTP "+c.getResponseCode());
            try(InputStream in=c.getInputStream(); ByteArrayOutputStream out=new ByteArrayOutputStream()){
                byte[] buf=new byte[4096];int n,total=0;
                while((n=in.read(buf))!=-1){total+=n;if(total>512000)throw new IOException("too large");out.write(buf,0,n);}
                return new JSONObject(new String(out.toByteArray(),StandardCharsets.UTF_8));
            }
        }finally{c.disconnect();}
    }
    private void check() throws Exception {
        JSONObject d=fetch();long now=System.currentTimeMillis();
        long checked=parse(d.getString("checkedAt"));
        if(d.getInt("version")!=1||checked>now+5*60000L||checked<now-45*60000L||d.getInt("healthy")<1)return;
        JSONArray rows=d.getJSONArray("items");
        if(rows.length()>40)return;
        SharedPreferences prefs=getSharedPreferences(PREF,MODE_PRIVATE);
        int mode=prefs.getInt("mode",0);long enabled=prefs.getLong("enabledAt",now);
        Set<String> seen=new HashSet<>(prefs.getStringSet("seen",Collections.emptySet()));
        Set<String> keep=new HashSet<>();List<JSONObject> eligible=new ArrayList<>();
        for(int i=0;i<rows.length();i++){
            JSONObject r=rows.getJSONObject(i);String id=r.getString("id");
            if(!id.matches("[a-f0-9]{24}"))return;
            if(seen.contains(id))keep.add(id);
            if(seen.contains(id)||!"ok".equals(r.getString("status")))continue;
            long published=parse(r.getString("publishedAt")),first=parse(r.getString("firstSeen"));
            if(published>checked||published<now-2*3600000L||first<enabled||first>checked)continue;
            if(mode==1&&!"공식기관 제목".equals(r.getString("level")))continue;
            if(r.getString("title").isEmpty()||r.getString("title").length()>1000)continue;
            eligible.add(r);keep.add(id);
        }
        if(stopped||mode==0||mode(this)!=mode||!permitted(this)||prefs.getLong("enabledAt",now)!=enabled)return;
        if(!eligible.isEmpty()){
            String title=eligible.get(0).getString("title");
            String body=eligible.size()>1?title+" 외 "+(eligible.size()-1)+"건":title;
            PendingIntent launch=PendingIntent.getActivity(this,0,new Intent(this,MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP),PendingIntent.FLAG_UPDATE_CURRENT|PendingIntent.FLAG_IMMUTABLE);
            Notification n=new Notification.Builder(this,CHANNEL).setSmallIcon(android.R.drawable.ic_dialog_info)
                .setContentTitle("경제뉴스 확인 후보").setContentText(body).setStyle(new Notification.BigTextStyle().bigText(body+"\n제목 기반 · 사실 및 영향 미검증"))
                .setContentIntent(launch).setAutoCancel(true).build();
            getSystemService(NotificationManager.class).notify(JOB,n);
        }
        prefs.edit().putStringSet("seen",keep).apply();
    }
}
