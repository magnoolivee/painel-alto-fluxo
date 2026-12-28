package br.com.magnoolivee.deliveryops.repository;
import br.com.magnoolivee.deliveryops.domain.Demand;
import org.springframework.data.jpa.repository.*;
import org.springframework.data.repository.query.Param;
import java.util.*;
public interface DemandRepository extends JpaRepository<Demand,Long> {
  Optional<Demand> findByExternalId(String externalId);
  List<Demand> findAllByOrderByCreatedAtDesc();
  @Query(value="SELECT COALESCE(assignee,'sem responsavel') AS assignee, COUNT(*) AS total FROM demands WHERE status <> 'CONCLUIDO' GROUP BY assignee ORDER BY total DESC", nativeQuery=true)
  List<Map<String,Object>> openLoadByAssignee();
  @Query(value="SELECT status, COUNT(*) AS total FROM demands GROUP BY status", nativeQuery=true)
  List<Map<String,Object>> countByStatus();
  @Query(value="SELECT COUNT(*) FROM demands d WHERE d.status <> 'CONCLUIDO' AND (SELECT COUNT(*) FROM demands o WHERE o.assignee = d.assignee AND o.status <> 'CONCLUIDO') >= 4", nativeQuery=true)
  long countInOverloadedQueues();
}
