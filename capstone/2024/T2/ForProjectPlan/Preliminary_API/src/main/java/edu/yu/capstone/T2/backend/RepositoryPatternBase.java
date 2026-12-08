package edu.yu.capstone.T2.backend;

import com.mongodb.client.MongoDatabase;
import org.bson.BSONObject;


public abstract class RepositoryPatternBase {
    private MongoDatabase mongoDB;
    public RepositoryPatternBase (String URI){
        connect(URI);
    }

    /**
     * included JIC needed for outside use, shouldn't be needed
     * @return true iff the txID has already been used in a previous interaction with the mongoDB cluster
     */
    abstract boolean committedAlready();

    /**
     * Get the BSON of the transaction log for the parts of the transaction that have already been updated by the mongo cluster
     * @return BSONObject that is the transaction log collection related to the txID of the TransactionBase
     */
    abstract BSONObject getPreviouslyCommitted();

    /**
     * Initiate this Objects connection to mongo and sets the mongoDB variable
     */
    abstract void connect(String uri);

    /**
     * Commits a buy based on the provided TX,
     *      Implements all logic required for a commit, including ensuring idempotency
     */
    abstract void commitBuy(TransactionDetails tx);
    /**
     * Commits a sell based on the provided TX,
     *      Implements all logic required for a commit, including ensuring idempotency
     */
    abstract void commitSell(TransactionDetails tx);
    /**
     * Commits a new Client based on the provided TX,
     *      Implements all logic required for a commit, including ensuring idempotency
     */
    abstract void commitNewClient(TransactionDetails tx);
}
