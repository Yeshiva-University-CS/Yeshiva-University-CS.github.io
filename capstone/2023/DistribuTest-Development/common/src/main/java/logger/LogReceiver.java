package logger;

public interface LogReceiver {
    void consume(String topic);
}
