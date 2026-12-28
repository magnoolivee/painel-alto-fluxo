package br.com.magnoolivee.deliveryops.repository;
import br.com.magnoolivee.deliveryops.domain.Sprint;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.Optional;
public interface SprintRepository extends JpaRepository<Sprint,Long> { Optional<Sprint> findFirstByActiveTrue(); }
