package edu.yu.capstone.T2.frontend;

/**
 * A basic Submission API to our system
 *      you will have a transactionID returned to keep track of the output to the Queue of Truth
 */
public interface Submission{
    long submitBuy(int clientID, int stockID, int buyAmount);
    long submitSell(int clientID, int stockID, int sellAmount);
    long addClient(int clientID, int startingBalance);
}
