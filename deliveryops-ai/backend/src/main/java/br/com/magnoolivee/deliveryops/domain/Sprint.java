package br.com.magnoolivee.deliveryops.domain;
import jakarta.persistence.*;
import java.time.LocalDate;
@Entity @Table(name="sprints")
public class Sprint {
  @Id @GeneratedValue(strategy=GenerationType.IDENTITY) private Long id;
  @Column(nullable=false) private String name;
  private String goal;
  private LocalDate startsOn; private LocalDate endsOn;
  private boolean active;
  protected Sprint() {}
  public Sprint(String name,String goal,LocalDate s,LocalDate e,boolean active){this.name=name;this.goal=goal;this.startsOn=s;this.endsOn=e;this.active=active;}
  public Long getId(){return id;} public String getName(){return name;} public String getGoal(){return goal;}
  public LocalDate getStartsOn(){return startsOn;} public LocalDate getEndsOn(){return endsOn;} public boolean isActive(){return active;}
}
