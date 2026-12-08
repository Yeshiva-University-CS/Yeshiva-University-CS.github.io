package yu.cs.capstone.v1.DataRouter.entity;

import jakarta.persistence.*;
import lombok.AllArgsConstructor;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.io.Serializable;
import java.time.LocalDateTime;
import java.util.UUID;

@NoArgsConstructor
@AllArgsConstructor
@Data
@Entity
@Table(name = "file_metadata")
public class FileMetadata {

    // Primary key class for composite key
    @Embeddable
    @Data
    @AllArgsConstructor
    @NoArgsConstructor
    public static class FileMetadataId implements Serializable {
        @Column(name = "bucket_name", length = 63, nullable = false)
        private String bucketName;

        @Column(name = "file_name", length = 1024, nullable = false)
        private String fileName;
    }

    @EmbeddedId
    private FileMetadataId id;

    @Column(name = "file_id", nullable = false)
    private UUID fileId;

    @Column (name = "date_added", nullable = false)
    private LocalDateTime dateAdded;

    public FileMetadata(String bucketName, String fileName, UUID uuId) {
        this(new FileMetadataId(bucketName, fileName), uuId, LocalDateTime.now());
    }
}