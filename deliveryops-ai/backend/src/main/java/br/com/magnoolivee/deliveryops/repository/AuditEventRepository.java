package br.com.magnoolivee.deliveryops.repository;
import br.com.magnoolivee.deliveryops.domain.AuditEvent;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.List;
public interface AuditEventRepository extends JpaRepository<AuditEvent,Long> { List<AuditEvent> findTop20ByOrderByCreatedAtDesc(); }
