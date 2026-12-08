package logger;

public interface LogDispatcher {
    void log(LogMessage message);
    void start();
}
