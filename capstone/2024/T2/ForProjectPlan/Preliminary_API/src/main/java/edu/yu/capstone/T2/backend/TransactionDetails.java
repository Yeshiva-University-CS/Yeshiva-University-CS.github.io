package edu.yu.capstone.T2.backend;

import java.io.*;

public class TransactionDetails {

    private int clientID;
    private int stockID;
    private int stockAmount;
    private TransactionType transactionType;
    private int dollarValue;
    private long transactionID;

    /**
     * Basic constructor
     * @param clientID
     * @param stockID
     * @param stockAmount
     * @param transactionType
     * @param dollarValue
     * @param transactionID
     */
    public TransactionDetails(int clientID, int stockID, int stockAmount, TransactionType transactionType, int dollarValue, long transactionID){
        this.clientID = clientID;
        this.stockID = stockID;
        this.stockAmount = stockAmount;
        this.transactionType = transactionType;
        this.dollarValue = dollarValue;
        this.transactionID = transactionID;
    }

    public byte[] serialize() throws IOException{
        ByteArrayOutputStream baos = new ByteArrayOutputStream();
        DataOutputStream dos = new DataOutputStream(baos);

        dos.writeInt(this.getClientID());
        dos.writeInt(this.getStockID());
        dos.writeInt(this.getStockAmount());
        dos.writeInt(this.getTransactionType().ordinal());
        dos.writeInt(this.getDollarValue());
        dos.writeLong(this.getTransactionID());

        return baos.toByteArray();
    }
    public static TransactionDetails deserialize(byte[] arr) throws IOException{
        ByteArrayInputStream bais = new ByteArrayInputStream(arr);
        DataInputStream dis = new DataInputStream(bais);

        int clientID = dis.readInt();
        int stockID = dis.readInt();
        int stockAmount = dis.readInt();
        TransactionType transactionType = TransactionType.values()[dis.readInt()];
        int dollarValue = dis.readInt();
        long transactionID = dis.readLong();

        return new TransactionDetails(clientID, stockID, stockAmount, transactionType, dollarValue, transactionID);
    }

    // Getters
    public int getClientID() {
        return clientID;
    }
    public int getStockID() {
        return stockID;
    }
    public int getStockAmount() {
        return stockAmount;
    }
    public TransactionType getTransactionType() {
        return transactionType;
    }
    public int getDollarValue() {
        return dollarValue;
    }
    public long getTransactionID() {
        return transactionID;
    }

}
