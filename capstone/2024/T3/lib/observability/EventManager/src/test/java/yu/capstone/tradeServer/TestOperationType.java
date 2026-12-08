package yu.capstone.tradeServer;

import static org.junit.Assert.assertEquals;

import org.junit.Test;

import edu.yu.capstone.tradeServer.t3.observe.OperationType;


public class TestOperationType {

    @Test
    public void testApplyPlus() {

        OperationType type = OperationType.PLUS;
        double[] values = {1,2,3,4};
        double actual = OperationType.apply(type, values);
        double expected = 10;

        assertEquals(expected, actual, 0.1);
    }
    


    @Test
    public void testApplyTimes() {

        OperationType type = OperationType.TIMES;
        double[] values = { 1, 2, 3, 4 };
        double actual = OperationType.apply(type, values);
        double expected = 24;

        assertEquals(expected, actual, 0.1);
    }

    @Test
    public void testApplyAverage() {

        OperationType type = OperationType.AVERAGE;
        double[] values = { 1, 2, 3, 4 };
        double actual = OperationType.apply(type, values);
        double expected = (double)(1 + 2 + 3 + 4) / (double)4;

        assertEquals(expected, actual, 0.1);
    }

}
