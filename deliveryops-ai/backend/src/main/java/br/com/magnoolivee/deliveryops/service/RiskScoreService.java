package br.com.magnoolivee.deliveryops.service;
import br.com.magnoolivee.deliveryops.domain.Demand;
import org.springframework.stereotype.Service;
import java.time.*;
import java.util.*;
import static br.com.magnoolivee.deliveryops.domain.Enums.*;
/** IA explicavel: regras transparentes geram score + motivos. Humano decide. */
@Service
public class RiskScoreService {
  public record Risk(int score, String level, List<String> reasons) {}
  public Risk evaluate(Demand d, long assigneeOpenLoad) {
    if (d.getStatus() == DemandStatus.CONCLUIDO) return new Risk(0, "CONCLUIDO", List.of("demanda concluida"));
    int score = 0; List<String> reasons = new ArrayList<>();
    switch (d.getPriority()) {
      case CRITICA -> { score += 40; reasons.add("prioridade critica (+40)"); }
      case ALTA -> { score += 25; reasons.add("prioridade alta (+25)"); }
      case MEDIA -> { score += 10; reasons.add("prioridade media (+10)"); }
      case BAIXA -> reasons.add("prioridade baixa (+0)");
    }
    if (d.getType() == DemandType.INCIDENTE) { score += 20; reasons.add("incidente em producao (+20)"); }
    if (d.isBlocked()) { score += 20; reasons.add("bloqueada por dependencia (+20)"); }
    long ageDays = Math.max(0, Duration.between(d.getCreatedAt(), Instant.now()).toDays());
    if (ageDays >= 7) { score += 15; reasons.add("aberta ha " + ageDays + " dias (+15)"); }
    else if (ageDays >= 3) { score += 8; reasons.add("aberta ha " + ageDays + " dias (+8)"); }
    if (assigneeOpenLoad >= 4) { score += 10; reasons.add("responsavel com " + assigneeOpenLoad + " demandas abertas (+10)"); }
    score = Math.min(100, score);
    String level = score >= 70 ? "ALTO" : score >= 40 ? "MEDIO" : "BAIXO";
    return new Risk(score, level, reasons);
  }
}
