package edu.yu.cs.capstone.ClientDataRoutingService;

import static org.junit.Assert.assertEquals;

import org.junit.Test;

import com.google.gson.Gson;

public class BasicTest {
    @Test
    public void gsonTest(){
        Gson g = new Gson();
        DataMessage dm =  new DataMessage("AAPL", 10, 12.3, 123.0);
        dm.setClientId("xyz123");
        String to = g.toJson(dm);
        System.out.println(to);
        DataMessage dm2 = g.fromJson(to, DataMessage.class);
        assertEquals("AAPL", dm2.getSymbol());

    }

    public class DataMessage {
        private String clientId;
        private final String symbol;
        private final int quantity;
        private final double price;
        private final double marketValue;
        public DataMessage(String symbol, int quantity, double price, double marketValue){
            this.symbol = symbol;
            this.quantity = quantity;
            this.price = price;
            this.marketValue = marketValue;
        }
    
        public void setClientId(String clientId){
            this.clientId = clientId;
        }

        public String getSymbol(){
            return this.symbol;
        }
    }
}
