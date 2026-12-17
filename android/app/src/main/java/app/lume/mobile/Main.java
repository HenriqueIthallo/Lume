package app.lume.mobile;

import android.app.*;
import android.content.*;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.net.Uri;
import android.os.*;
import android.view.*;
import android.webkit.*;
import android.widget.*;
import java.io.*;
import java.util.Objects;

public final class Main extends Activity {
    private final Handler ui=new Handler(Looper.getMainLooper());
    private WebView web;
    private TextView intro;
    private ValueCallback<Uri[]> picker;
    private byte[] pending;
    private String origin,token;
    @Override protected void onCreate(Bundle state){
        super.onCreate(state);
        FrameLayout frame=new FrameLayout(this);
        setContentView(frame);
        if(Build.VERSION.SDK_INT>=30) {
            getWindow().setDecorFitsSystemWindows(false);
            frame.setOnApplyWindowInsetsListener((view,insets)->{
                android.graphics.Insets p=insets.getInsets(WindowInsets.Type.systemBars()|WindowInsets.Type.displayCutout()|WindowInsets.Type.ime());
                view.setPadding(p.left,p.top,p.right,p.bottom);
                return WindowInsets.CONSUMED;
            });
        }
        web=new WebView(this);
        web.setBackgroundColor(Color.rgb(250,248,243));
        frame.addView(web);
        intro=new TextView(this);
        intro.setText("✦  Lume\n\nPreparando seu espaço…");
        intro.setTextColor(Color.rgb(34,76,67));intro.setTextSize(19);intro.setGravity(Gravity.CENTER);
        frame.addView(intro);
        startForegroundService(new Intent(this,Core.class));
        if(Build.VERSION.SDK_INT>=33 && checkSelfPermission("android.permission.POST_NOTIFICATIONS")!=PackageManager.PERMISSION_GRANTED)
            requestPermissions(new String[]{"android.permission.POST_NOTIFICATIONS"},12);
        connect();
    }
    private void connect(){
        if(isFinishing()||isDestroyed())return;
        if(Core.failure!=null){
            intro.setText(Core.failure+"\nToque para encerrar.");
            intro.setOnClickListener(v->stop());return;
        }
        String address=Core.address;
        if(address==null){ui.postDelayed(this::connect,200);return;}
        origin=address.substring(0,address.indexOf("/#"));
        token=address.substring(address.indexOf('#')+1);
        WebSettings s=web.getSettings();
        s.setJavaScriptEnabled(true);s.setDomStorageEnabled(true);
        s.setAllowFileAccess(false);s.setAllowContentAccess(false);
        s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        s.setCacheMode(WebSettings.LOAD_NO_CACHE);
        web.setWebViewClient(new WebViewClient(){
            @Override public boolean shouldOverrideUrlLoading(WebView v,WebResourceRequest req){return true;}
            @Override public WebResourceResponse shouldInterceptRequest(WebView v,WebResourceRequest req){
                if(req.getUrl().toString().startsWith(origin+"/"))return null;
                return new WebResourceResponse("text/plain","UTF-8",new ByteArrayInputStream(new byte[0]));
            }
            @Override public void onPageFinished(WebView v,String url){intro.setVisibility(View.GONE);}
        });
        web.setWebChromeClient(new WebChromeClient(){
            @Override public boolean onShowFileChooser(WebView w,ValueCallback<Uri[]> cb,FileChooserParams params){
                if(picker!=null)picker.onReceiveValue(null);
                picker=cb;
                Intent i=new Intent(Intent.ACTION_OPEN_DOCUMENT).setType("*/*").addCategory(Intent.CATEGORY_OPENABLE);
                i.putExtra(Intent.EXTRA_ALLOW_MULTIPLE,true);
                startActivityForResult(i,10);return true;
            }
        });
        web.addJavascriptInterface(new Bridge(),"LumeAndroid");
        web.loadUrl(address);
        ui.postDelayed(()->checkRelease(false),4500);
    }
    private boolean checking;
    private void checkRelease(boolean manual){
        String project=BuildConfig.UPDATES;
        if(checking || isDestroyed() || isFinishing())return;
        if(!project.matches("[a-zA-Z0-9_.-]+/[a-zA-Z0-9_.-]+")){
            if(manual)message("Este APK não tem canal configurado.");
            return;
        }
        android.content.SharedPreferences prefs=getSharedPreferences("updates",MODE_PRIVATE);
        if(!manual && System.currentTimeMillis()-prefs.getLong("last",0)<86400000L)return;
        checking=true;
        if(manual)message("Consultando versões no GitHub…");
        new Thread(()->{
            java.net.HttpURLConnection c=null;
            try{
                String api="https://api.github.com/repos/"+project+"/releases/tags/lab-latest";
                c=(java.net.HttpURLConnection)new java.net.URL(api).openConnection();
                c.setConnectTimeout(9000);c.setReadTimeout(9000);c.setInstanceFollowRedirects(false);
                c.setRequestProperty("User-Agent","Lume-Android");
                if(c.getResponseCode()!=200)throw new IOException();
                StringBuilder data=new StringBuilder();
                try(Reader in=new InputStreamReader(c.getInputStream(),"UTF-8")){
                    char[] buf=new char[4096]; int n;
                    while((n=in.read(buf))!=-1){
                        if(data.length()+n>500000)throw new IOException();
                        data.append(buf,0,n);
                    }
                }
                org.json.JSONObject release=new org.json.JSONObject(data.toString());
                String tag=release.getString("name").replace("Lume Lab ","v");
                if(!tag.matches("v[0-9]{1,3}[.][0-9]{1,3}[.][0-9]{1,3}"))throw new IOException();
                String[] digits=tag.substring(1).split("[.]");
                int code=Integer.parseInt(digits[0])*1000000+Integer.parseInt(digits[1])*1000+Integer.parseInt(digits[2]);
                String link="https://github.com/"+project+"/releases/download/lab-latest/Lume-Lab.apk";
                org.json.JSONArray assets=release.getJSONArray("assets");
                boolean found=false;
                for(int i=0;i<assets.length();i++)
                    if(link.equals(assets.getJSONObject(i).getString("browser_download_url")))found=true;
                if(!found)throw new IOException();
                prefs.edit().putLong("last",System.currentTimeMillis()).apply();
                ui.post(()->{
                    if(isFinishing()||isDestroyed())return;
                    if(code<=BuildConfig.VERSION_CODE){if(manual)message("Você já tem a versão mais recente.");return;}
                    new AlertDialog.Builder(this).setTitle("Lume "+tag+" disponível")
                      .setMessage("Baixar o APK pelo navegador? Aguarde as tarefas terminarem antes de instalar.")
                      .setNegativeButton("Depois",null).setPositiveButton("Baixar",(dialog,which)->{
                        try{startActivity(new Intent(Intent.ACTION_VIEW,Uri.parse(link)));}
                        catch(ActivityNotFoundException e){message("Abra o GitHub em um navegador.");}
                      }).show();
                });
            } catch(Exception ex){if(manual)message("Falha ao consultar versões. Tente novamente mais tarde.");}
            finally{if(c!=null)c.disconnect();ui.post(()->checking=false);}
        },"lume-update").start();
    }
    public final class Bridge {
        @JavascriptInterface public void checkVersion(String key){
            if(token!=null && token.equals(key))ui.post(()->checkRelease(true));
        }
        @JavascriptInterface public void save(String key,String name,String encoded){
            if(!Objects.equals(key,token)||encoded==null||encoded.length()>48000000)return;
            ui.post(()->{
                if(pending!=null||isFinishing())return;
                try{
                    pending=android.util.Base64.decode(encoded,android.util.Base64.DEFAULT);
                    Intent i=new Intent(Intent.ACTION_CREATE_DOCUMENT).setType("application/octet-stream")
                            .addCategory(Intent.CATEGORY_OPENABLE).putExtra(Intent.EXTRA_TITLE,new File(name).getName());
                    startActivityForResult(i,11);
                }catch(Exception e){pending=null;message("Não foi possível preparar o arquivo.");}
            });
        }
        @JavascriptInterface public void closeSession(String key){
            if(Objects.equals(token,key))ui.post(()->stop());
        }
    }
    private void stop(){
        startService(new Intent(this,Core.class).setAction("stop"));
        finishAndRemoveTask();
    }
    private void message(String m){ui.post(()->Toast.makeText(this,m,Toast.LENGTH_SHORT).show());}
    @Override public void onActivityResult(int code,int result,Intent data){
        super.onActivityResult(code,result,data);
        if(code==10 && picker!=null){
            Uri[] uris=WebChromeClient.FileChooserParams.parseResult(result,data);
            if(result==RESULT_OK&&data!=null&&data.getClipData()!=null){
                ClipData clip=data.getClipData();uris=new Uri[Math.min(16,clip.getItemCount())];
                for(int n=0;n<uris.length;n++)uris[n]=clip.getItemAt(n).getUri();
            }
            if(uris!=null)for(Uri u:uris)if(u==null||!"content".equals(u.getScheme())){uris=null;break;}
            picker.onReceiveValue(uris);picker=null;
        }
        if(code==11){
            byte[] raw=pending;pending=null;
            if(raw==null||result!=RESULT_OK||data==null||data.getData()==null)return;
            Uri uri=data.getData();
            if(!"content".equals(uri.getScheme()))return;
            new Thread(()->{
                try(OutputStream out=getContentResolver().openOutputStream(uri,"wt")){
                    out.write(raw);message("Arquivo salvo.");
                }catch(Exception e){message("Falha ao salvar.");}
            }).start();
        }
    }
    @Override public void onBackPressed(){
        web.evaluateJavascript("(()=>{const d=document.querySelector('dialog[open]');if(d){d.close();return true}return false})()",r->{if(!"true".equals(r))moveTaskToBack(true);});
    }
    @Override protected void onDestroy(){
        ui.removeCallbacksAndMessages(null);
        if(picker!=null)picker.onReceiveValue(null);
        if(web!=null){web.removeJavascriptInterface("LumeAndroid");web.destroy();}
        super.onDestroy();
    }
}
