.class public Lcom/smokeydev/ff22lan/LocalConfigWriter;
.super Ljava/lang/Object;

.method public static write(Landroid/content/Context;)V
    .locals 6

    :try_start_0
    invoke-virtual {p0}, Landroid/content/Context;->getExternalFilesDir(Ljava/lang/String;)Ljava/io/File;
    move-result-object v0
    new-instance v1, Ljava/io/File;
    const-string v2, "localConfig.json"
    invoke-direct {v1, v0, v2}, Ljava/io/File;-><init>(Ljava/io/File;Ljava/lang/String;)V
    invoke-virtual {p0}, Landroid/content/Context;->getAssets()Landroid/content/res/AssetManager;
    move-result-object v3
    invoke-virtual {v3, v2}, Landroid/content/res/AssetManager;->open(Ljava/lang/String;)Ljava/io/InputStream;
    move-result-object v3
    new-instance v4, Ljava/io/FileOutputStream;
    invoke-direct {v4, v1}, Ljava/io/FileOutputStream;-><init>(Ljava/io/File;)V
    const/16 v5, 0x400
    new-array v5, v5, [B

    :loop_0
    invoke-virtual {v3, v5}, Ljava/io/InputStream;->read([B)I
    move-result v2
    if-ltz v2, :done_0
    const/4 v1, 0x0
    invoke-virtual {v4, v5, v1, v2}, Ljava/io/OutputStream;->write([BII)V
    goto :loop_0

    :done_0
    invoke-virtual {v4}, Ljava/io/FileOutputStream;->close()V
    invoke-virtual {v3}, Ljava/io/InputStream;->close()V
    :try_end_0
    .catch Ljava/lang/Exception; {:try_start_0 .. :try_end_0} :catch_0

    :catch_0
    return-void
.end method
