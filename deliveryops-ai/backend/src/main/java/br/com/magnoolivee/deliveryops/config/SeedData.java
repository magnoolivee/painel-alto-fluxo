package br.com.magnoolivee.deliveryops.config;
import br.com.magnoolivee.deliveryops.domain.*;
import br.com.magnoolivee.deliveryops.repository.*;
import org.springframework.boot.CommandLineRunner;
import org.springframework.stereotype.Component;
import java.time.LocalDate;
import static br.com.magnoolivee.deliveryops.domain.Enums.*;
@Component
public class SeedData implements CommandLineRunner {
  private final DemandRepository demands; private final SprintRepository sprints;
  public SeedData(DemandRepository d, SprintRepository s){ demands=d; sprints=s; }
  public void run(String... args){
    if (demands.count() > 0) return;
    Sprint sprint = sprints.save(new Sprint("Sprint 1", "Fila de validacao com prazo, risco e operacao",
      LocalDate.now(), LocalDate.now().plusDays(14), true));
    demands.save(new Demand("Incidente: fila de validacao documental lenta", "Investigar gargalo e SLA",
      DemandType.INCIDENTE, DemandStatus.FAZENDO, Priority.CRITICA, "Magno", sprint, false, null, "SEED", null));
    demands.save(new Demand("Historia: score de risco explicavel", "IA sugere, humano decide, motivo visivel",
      DemandType.HISTORIA, DemandStatus.A_FAZER, Priority.ALTA, "Magno", sprint, false, null, "SEED", null));
    demands.save(new Demand("Tarefa: dashboard SQL de carga da equipe", "JOIN, GROUP BY, HAVING e subconsulta",
      DemandType.TAREFA, DemandStatus.REVISAO, Priority.MEDIA, "Equipe Dados", sprint, true, null, "SEED", null));
    demands.save(new Demand("Melhoria: cache ETag na GitHub API", "Evitar rate limit e cair com fallback",
      DemandType.MELHORIA, DemandStatus.BACKLOG, Priority.ALTA, "Equipe Plataforma", sprint, false, null, "SEED", null));
  }
}
