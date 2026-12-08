package yu.cs.capstone.v1.DataRouter.repository;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;
import yu.cs.capstone.v1.DataRouter.entity.FileMetadata;

import java.util.Optional;

@Repository
public interface FileMetadataRepository extends JpaRepository<FileMetadata, FileMetadata.FileMetadataId> {
    Optional<FileMetadata> findByIdBucketNameAndIdFileName(String bucketName, String fileName);
}
