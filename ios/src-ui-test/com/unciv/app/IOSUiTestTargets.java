package com.unciv.app;

import com.badlogic.gdx.math.Vector2;
import com.badlogic.gdx.scenes.scene2d.Actor;
import com.badlogic.gdx.scenes.scene2d.Group;
import com.badlogic.gdx.scenes.scene2d.Stage;
import com.badlogic.gdx.scenes.scene2d.ui.Label;

/**
 * Says where on the screen each text can be tapped, so that UI tests need no coordinates that go stale with the next change of a layout.
 * One line for each: x, y and the text, separated by tabs. x and y are parts of the screen from the top left, as XCTest takes them.
 * What has no text can be given a name that begins with "unciv.", which then stands for the text.
 * Only what a tap would reach: nothing that is covered or scrolled out of view.
 */
final class IOSUiTestTargets {
    private static final int MOST = 80;

    private final StringBuilder lines = new StringBuilder();
    private final Vector2 place = new Vector2();
    private int count;

    static String of(Stage stage, int screenWidth, int screenHeight) {
        IOSUiTestTargets targets = new IOSUiTestTargets();
        targets.collect(stage.getRoot(), stage, screenWidth, screenHeight);
        return targets.lines.toString();
    }

    private void collect(Actor actor, Stage stage, int screenWidth, int screenHeight) {
        if (!actor.isVisible() || count >= MOST) return;
        String name = actor.getName();
        if (name != null && name.startsWith("unciv.")) add(actor, name, stage, screenWidth, screenHeight);
        if (actor instanceof Label) add(actor, textOf((Label) actor), stage, screenWidth, screenHeight);
        else if (actor instanceof Group) {
            Group group = (Group) actor;
            for (int i = 0; i < group.getChildren().size; i++) collect(group.getChild(i), stage, screenWidth, screenHeight);
        }
    }

    /** Without the marks for colours */
    private static String textOf(Label label) {
        return label.getText().toString().replaceAll("\\[(#[0-9a-fA-F]+)?\\]", "").replace('\n', ' ').replace('\t', ' ').trim();
    }

    private void add(Actor actor, String text, Stage stage, int screenWidth, int screenHeight) {
        if (text.isEmpty() || text.length() > 60) return;
        actor.localToStageCoordinates(place.set(actor.getWidth() / 2, actor.getHeight() / 2));
        Actor hit = stage.hit(place.x, place.y, true);
        // Either it itself or something in it, or the button it is on
        if (hit == null || hit == stage.getRoot() || !actor.isDescendantOf(hit) && !hit.isDescendantOf(actor)) return;
        stage.stageToScreenCoordinates(place);
        if (place.x < 0 || place.y < 0 || place.x > screenWidth || place.y > screenHeight) return;
        lines.append(Math.round(place.x / screenWidth * 10000) / 10000f).append('\t')
            .append(Math.round(place.y / screenHeight * 10000) / 10000f).append('\t').append(text).append('\n');
        count++;
    }
}
