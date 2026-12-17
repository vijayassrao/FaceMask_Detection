package com.vijayassrao.maskscope;

import java.io.*;
import java.net.*;
import java.util.concurrent.atomic.AtomicBoolean;

/** Reads a direct MJPEG stream. One JPEG can be in flight to the WebView. */
final class LanCamera implements Runnable {
    interface Listener { void receive(long id, byte[] jpeg); }
    private final String address;
    final long id;
    private final Listener listener;
    private volatile boolean stopped;
    private volatile HttpURLConnection connection;
    final AtomicBoolean ready = new AtomicBoolean(true);

    LanCamera(String address, long id, Listener listener) {
        this.address = address;
        this.id = id;
        this.listener = listener;
    }

    void stop() {
        stopped = true;
        HttpURLConnection active = connection;
        if (active != null) new Thread(active::disconnect).start();
    }

    static URL validate(String address) throws Exception {
        URL url = new URL(address);
        if (!("http".equals(url.getProtocol()) || "https".equals(url.getProtocol()))
            || url.getUserInfo() != null || url.getRef() != null
            || !url.getHost().matches("[0-9]{1,3}(\\.[0-9]{1,3}){3}")) {
            throw new IOException("Invalid stream URL");
        }
        String[] parts = url.getHost().split("\\.");
        byte[] ip = new byte[4];
        for (int i = 0; i < 4; ++i) {
            int octet = Integer.parseInt(parts[i]);
            if (octet > 255 || !Integer.toString(octet).equals(parts[i])) throw new IOException();
            ip[i] = (byte)octet;
        }
        if (!InetAddress.getByAddress(ip).isSiteLocalAddress()) throw new IOException();
        return url;
    }

    @Override public void run() {
        try {
            connection = (HttpURLConnection)validate(address).openConnection(Proxy.NO_PROXY);
            if (stopped) return;
            connection.setInstanceFollowRedirects(false);
            connection.setUseCaches(false);
            connection.setConnectTimeout(6000);
            connection.setReadTimeout(6000);
            if (connection.getResponseCode() != 200) throw new IOException();
            try (InputStream input = new BufferedInputStream(connection.getInputStream(), 65536)) {
                while (!stopped) {
                    byte[] jpeg = readFrame(input);
                    if (!stopped && ready.compareAndSet(true, false)) listener.receive(id, jpeg);
                }
            }
        } catch (Exception error) {
            if (!stopped) listener.receive(id, null);
        } finally {
            if (connection != null) connection.disconnect();
        }
    }

    static byte[] readFrame(InputStream input) throws IOException {
        int last = -1;
        ByteArrayOutputStream jpeg = null;
        for (int i = 0; i < 5000000; i++) {
            int b = input.read();
            if (b < 0) throw new EOFException();
            if (jpeg == null) {
                if (last == 255 && b == 216) {
                    jpeg = new ByteArrayOutputStream(65536);
                    jpeg.write(255);
                    jpeg.write(216);
                }
            } else {
                jpeg.write(b);
                if (last == 255 && b == 217) return jpeg.toByteArray();
            }
            last = b;
        }
        throw new IOException("Missing or oversized frame");
    }
}
