package logging;

import java.util.*;

public interface LogAggregator {

    void subscribe(String topic);
    void subscribe(List<String> topics);
    void aggregateLogs(boolean afterCheckpoint);
    void clearLogs();
    List<String> getAggregatedLogs(int state);
    void close();
}
