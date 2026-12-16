package app.lume.mobile;

import android.app.*;
import android.content.*;
import android.os.*;
import com.chaquo.python.Python;
import com.chaquo.python.android.AndroidPlatform;
import java.io.*;
import java.nio.file.*;
import java.util.concurrent.atomic.AtomicBoolean;

public final class Core extends Service {
    static volatile String address, failure;
    static volatile boolean closing;
    private final AtomicBoolean started=new AtomicBoolean();
    private final Handler handler=new Handler(Looper.getMainLooper());
    private NotificationManager notifications;
    private PendingIntent open;
    private Notification ongoing(String text){
        Intent off=new Intent(this,Core.class).setAction("stop");
        PendingIntent stop=PendingIntent.getService(this,4,off,PendingIntent.FLAG_IMMUTABLE);
        return new Notification.Builder(this,"session").setSmallIcon(R.drawable.spark)
          .setContentTitle("Lume em execução").setContentText(text).setOngoing(true)
          .setContentIntent(open).addAction(new Notification.Action.Builder(android.R.drawable.ic_delete,"Encerrar",stop).build()).build();
    }
    @Override public void onCreate(){
        super.onCreate();
        notifications=getSystemService(NotificationManager.class);
        notifications.createNotificationChannel(new NotificationChannel("session","Sessão do Lume",NotificationManager.IMPORTANCE_LOW));
        notifications.createNotificationChannel(new NotificationChannel("events","Atividade",NotificationManager.IMPORTANCE_DEFAULT));
        open=PendingIntent.getActivity(this,1,new Intent(this,Main.class),PendingIntent.FLAG_IMMUTABLE);
        startForeground(1,ongoing("Iniciando seu espaço…"));
    }
    public void ready(String link){
        address=link;
        notifications.notify(1,ongoing("Sessão local ativa · toque para voltar"));
    }
    public void notice(String kind){
        notifications.notify(2,new Notification.Builder(this,"events").setSmallIcon(R.drawable.spark)
         .setContentTitle("Lume").setContentText(kind).setAutoCancel(true).setContentIntent(open).build());
    }
    @Override public int onStartCommand(Intent i,int flags,int id){
        if(i!=null && "stop".equals(i.getAction())){end();return START_NOT_STICKY;}
        if(started.compareAndSet(false,true)){
            new Thread(()->{
                try{
                    File zip=new File(getFilesDir(),"Lume.zip");
                    try(InputStream in=getAssets().open("Lume-3.zip")){
                        Files.copy(in,zip.toPath(),StandardCopyOption.REPLACE_EXISTING);
                    }
                    if(!Python.isStarted()) Python.start(new AndroidPlatform(this));
                    Python.getInstance().getModule("boot").callAttr("start",this,getFilesDir().getAbsolutePath(),zip.getAbsolutePath());
                }catch(Exception ex){
                    failure="Não foi possível iniciar o Lume. "+ex.getClass().getSimpleName();
                    notifications.notify(1,ongoing(failure));
                }
            },"lume-core").start();
        }
        return START_NOT_STICKY;
    }
    private void end(){
        closing=true;address=null;
        stopForeground(STOP_FOREGROUND_REMOVE);
        stopSelf();
        handler.postDelayed(()->android.os.Process.killProcess(android.os.Process.myPid()),300);
    }
    @Override public void onTimeout(int startId,int type){end();}
    @Override public IBinder onBind(Intent intent){return null;}
}
