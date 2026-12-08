import com.mongodb.ConnectionString;
import com.mongodb.MongoClientSettings;
import com.mongodb.client.MongoClient;
import com.mongodb.client.MongoClients;
import com.mongodb.client.MongoCollection;
import com.mongodb.client.MongoDatabase;
import org.bson.Document;
import org.bson.types.ObjectId;

public class VideoMetadataManager {

    private static final String MONGODB_URI = "mongodb://root:REDACTED@mongodbdriver-mongo-container-1:27017"; // Update with your MongoDB URI
    private static final String DATABASE_NAME = "video_metadata";
    private static final String COLLECTION_NAME = "videos";

    public static void main(String[] args) {
        String manifestFile = "manifest.json";
        String s3Location = "s3://testing1-gadi-polster/output_directoryoutput0.mp4";
        String user = "gpolster";
        TranscodingStatus status = TranscodingStatus.PENDING;
        int bitrate = 1000000;
        String fileName = "output_directoryoutput0.mp4";
        String objectKey = "output_directoryoutput0.mp4";

        saveMetadata(manifestFile, s3Location, user, status, bitrate, fileName, objectKey);
    }

    public static void saveMetadata(String manifestFile, String s3Location, String user,
                                    TranscodingStatus status, int bitrate, String fileName, String objectKey) {
        try (MongoClient mongoClient = MongoClients.create(MONGODB_URI)) {
            MongoDatabase database = mongoClient.getDatabase(DATABASE_NAME);
            MongoCollection<Document> collection = database.getCollection(COLLECTION_NAME);

            // Generate a unique identifier for the metadata document
            ObjectId id = new ObjectId();

            Document metadataDocument = new Document("_id", id) // Use generated ObjectId as _id field
                    .append("manifestFile", manifestFile)
                    .append("s3Location", s3Location)
                    .append("user", user)
                    .append("status", status.toString())
                    .append("bitrate", bitrate)
                    .append("fileName", fileName)
                    .append("objectKey", objectKey);

            collection.insertOne(metadataDocument);

            System.out.println("Metadata saved to MongoDB successfully with ID: " + id.toHexString());
        } catch (Exception e) {
            e.printStackTrace();
        }
    }

    public enum TranscodingStatus {
        PENDING, IN_PROGRESS, COMPLETED, FAILED
    }
}
